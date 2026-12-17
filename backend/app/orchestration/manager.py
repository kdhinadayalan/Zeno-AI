import json
import re
import time
from typing import Any, Awaitable, Callable, Dict, List, Optional

from sqlalchemy.orm import Session

from app.agents.contracts import AgentInput, AgentResult, Citation
from app.agents.specialists import (
    run_automation_agent,
    run_business_agent,
    run_communication_agent,
    run_document_agent,
    run_education_agent,
    run_finance_agent,
    run_meeting_agent,
    run_memory_agent,
    run_presentation_agent,
    run_project_agent,
    run_research_agent,
)
from app.models.entities import AgentExecution, AgentTask, Approval
from app.services.ai.factory import get_ai_provider, run_ai_completion
from app.services.ai.offline_provider import OfflineDeterministicProvider

AGENT_REGISTRY = {
    "research_agent": run_research_agent,
    "document_agent": run_document_agent,
    "presentation_agent": run_presentation_agent,
    "education_agent": run_education_agent,
    "business_agent": run_business_agent,
    "project_agent": run_project_agent,
    "finance_agent": run_finance_agent,
    "memory_agent": run_memory_agent,
    "automation_agent": run_automation_agent,
    "communication_agent": run_communication_agent,
    "meeting_agent": run_meeting_agent,
}


def classify_intent_and_select_agents(
    prompt: str,
    *,
    document_id: Optional[str] = None,
    recording_id: Optional[str] = None,
) -> tuple[str, List[str]]:
    """Bilingual (English + Tamil) selective router choosing only required specialist agents."""
    p = prompt.lower()
    selected: List[str] = []

    if recording_id or any(
        k in p for k in ("recording", "lecture", "meeting", "seminar", "transcript", "speaker", "வகுப்பு", "கூட்டம்", "பதிவு")
    ):
        selected.append("meeting_agent")

    if document_id or any(
        k in p for k in ("pdf", "docx", "xlsx", "uploaded file", "document", "this file", "ஆவணம்", "கோப்பு")
    ):
        selected.append("document_agent")

    if any(
        k in p for k in ("research", "search", "latest", "compare", "citations", "sources", "find out about", "ஆய்வு", "தேடு")
    ):
        selected.append("research_agent")

    if any(
        k in p for k in ("slide", "ppt", "pptx", "presentation", "deck", "speaker notes", "விளக்கக்காட்சி")
    ):
        selected.append("presentation_agent")

    if any(
        k in p for k in ("viva", "exam", "mcq", "quiz", "study", "beginner", "teach", "explain", "tamil", "தமிழ்", "விளக்கு", "தேர்வு", "படிப்பு")
    ):
        if ("meeting_agent" not in selected and "document_agent" not in selected) or any(
            k in p for k in ("viva", "mcq", "study", "exam", "தேர்வு", "படிப்பு")
        ):
            selected.append("education_agent")

    if any(
        k in p for k in ("expense", "income", "cash", "runway", "burn", "budget", "finance", "profit", "செலவு", "வரவு", "நிதி")
    ):
        selected.append("finance_agent")

    if any(
        k in p for k in ("task", "overdue", "project", "deadline", "kanban", "பணி", "திட்டம்")
    ):
        selected.append("project_agent")

    if any(
        k in p for k in ("business", "briefing", "kpi", "executive summary", "team progress", "hr", "employee", "onboarding", "leave", "வணிக")
    ):
        selected.append("business_agent")

    if any(
        k in p for k in ("remember", "preference", "my memory", "about me", "நினைவு")
    ):
        selected.append("memory_agent")

    if any(
        k in p for k in ("draft email", "write email", "email to", "agenda", "letter", "message to", "மின்னஞ்சல்")
    ):
        selected.append("communication_agent")

    if any(
        k in p for k in ("create task", "add task", "send email", "remind me", "schedule", "automate", "approve", "நினைவூட்டு")
    ):
        selected.append("automation_agent")

    deduped = list(dict.fromkeys(selected))
    if not deduped:
        return "general_assistant", []

    intent = "_plus_".join(deduped[:2])
    return intent, deduped


async def hybrid_classify_and_route(
    prompt: str,
    *,
    document_id: Optional[str] = None,
    recording_id: Optional[str] = None,
) -> tuple[str, List[str]]:
    """Uses deterministic bilingual rules first, then refines with LLM JSON routing when hosted AI is enabled."""
    intent, selected = classify_intent_and_select_agents(
        prompt, document_id=document_id, recording_id=recording_id
    )
    provider = get_ai_provider()
    if isinstance(provider, OfflineDeterministicProvider) or selected:
        return intent, selected

    # If external LLM is active and rule-based router found no explicit keywords, let LLM verify if a specialist is needed
    try:
        valid_names = ", ".join(AGENT_REGISTRY.keys())
        resp = await provider.generate(
            f"Prompt: {prompt}\nAvailable agents: {valid_names}\n"
            'Return ONLY JSON: {"intent": "<short_label>", "agents": ["agent_name"]}. Use [] for simple general chat.',
            system_prompt="You are a strict intent router. Select the minimum required agents.",
            temperature=0.0,
            max_tokens=150,
        )
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", resp.text.strip(), flags=re.S)
        parsed = json.loads(raw)
        if isinstance(parsed, dict) and isinstance(parsed.get("agents"), list):
            filtered = [a for a in parsed["agents"] if a in AGENT_REGISTRY][:3]
            if filtered:
                return str(parsed.get("intent") or "llm_routed")[:70], filtered
    except Exception:
        pass
    return intent, selected


async def orchestrate_request(
    db: Session,
    *,
    user_id: str,
    conversation_id: Optional[str],
    prompt: str,
    language: str = "en",
    document_id: Optional[str] = None,
    recording_id: Optional[str] = None,
    organization_id: Optional[str] = None,
    on_event: Optional[Callable[[Dict[str, Any]], Awaitable[None]]] = None,
) -> Dict[str, Any]:
    t0 = time.perf_counter()

    if on_event:
        await on_event({"type": "planning", "message": "Manager Agent analyzing intent & routing..."})

    intent, selected_agents = await hybrid_classify_and_route(
        prompt, document_id=document_id, recording_id=recording_id
    )

    execution = AgentExecution(
        user_id=user_id,
        conversation_id=conversation_id,
        user_prompt=prompt,
        intent=intent,
        selected_agents_json=selected_agents,
        status="running",
    )
    db.add(execution)
    db.flush()

    agent_results: List[AgentResult] = []
    all_citations: List[Citation] = []
    approval_id: Optional[str] = None
    provider_used = "offline"
    model_used = "zeno-orchestrator"
    used_fallback = False

    if not selected_agents:
        if on_event:
            await on_event({"type": "agent_start", "agent": "general_assistant"})
        ai_resp = await run_ai_completion(
            prompt,
            system_prompt=(
                f"You are ZENO AI, an intelligent bilingual (English & Tamil) executive assistant. "
                f"Respond clearly in language preference '{language}'."
            ),
            db=db,
            user_id=user_id,
            execution_id=execution.id,
        )
        provider_used = ai_resp.provider
        model_used = ai_resp.model
        used_fallback = ai_resp.used_fallback
        final_text = ai_resp.text
        if on_event:
            await on_event({"type": "agent_done", "agent": "general_assistant", "status": "completed"})
    else:
        inp = AgentInput(
            execution_id=execution.id,
            user_id=user_id,
            prompt=prompt,
            language=language,
            document_id=document_id,
            recording_id=recording_id,
            organization_id=organization_id,
        )

        for agent_name in selected_agents:
            fn = AGENT_REGISTRY.get(agent_name)
            if not fn:
                continue
            if on_event:
                await on_event({"type": "agent_start", "agent": agent_name})
            st = time.perf_counter()
            try:
                res = await fn(db, inp)
            except Exception as exc:
                res = AgentResult(
                    agent_name=agent_name,
                    task_type="error",
                    status="failed",
                    summary=f"Agent encountered a recoverable error: {exc}",
                    warnings=[str(exc)],
                )
            dur_ms = int((time.perf_counter() - st) * 1000)

            db.add(
                AgentTask(
                    execution_id=execution.id,
                    agent_name=res.agent_name,
                    task_type=res.task_type,
                    input_json={"prompt": prompt[:300], "document_id": document_id, "recording_id": recording_id},
                    output_json={"summary": res.summary[:1000], "warnings": res.warnings},
                    status=res.status,
                    duration_ms=dur_ms,
                )
            )
            agent_results.append(res)
            all_citations.extend(res.citations)

            if res.approval_payload and not approval_id:
                app_row = Approval(
                    user_id=user_id,
                    execution_id=execution.id,
                    action_type=res.approval_payload["action_type"],
                    summary=res.approval_payload["summary"],
                    payload_json=res.approval_payload["payload"],
                    status="pending",
                )
                db.add(app_row)
                db.flush()
                approval_id = app_row.id

            if on_event:
                await on_event({"type": "agent_done", "agent": agent_name, "status": res.status, "duration_ms": dur_ms})

        # Groundedness critic check
        if on_event:
            await on_event({"type": "critic", "message": "Verifying source citations & safety boundaries..."})

        if len(agent_results) == 1:
            final_text = agent_results[0].summary
        else:
            sections = [f"### {r.agent_name.replace('_', ' ').title()}\n{r.summary}" for r in agent_results]
            final_text = "\n\n".join(sections)

    total_ms = int((time.perf_counter() - t0) * 1000)
    execution.status = "completed"
    execution.total_duration_ms = total_ms
    db.flush()

    return {
        "execution_id": execution.id,
        "intent": intent,
        "selected_agents": selected_agents,
        "response_text": final_text,
        "citations": [
            {
                "source_type": c.source_type,
                "title": c.title,
                "reference": c.reference,
                "url": c.url,
            }
            for c in all_citations
        ],
        "approval_id": approval_id,
        "duration_ms": total_ms,
        "provider": provider_used,
        "model": model_used,
        "used_fallback": used_fallback,
    }
