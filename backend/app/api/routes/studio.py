from pathlib import Path
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.agents.contracts import AgentInput
from app.agents.specialists import run_presentation_agent, run_research_agent
from app.core.audit import record_audit_log
from app.core.config import get_settings
from app.core.deps import get_current_user
from app.database.base import get_db
from app.models.entities import (
    AgentExecution,
    AgentTask,
    GeneratedDocument,
    ResearchSource,
    User,
)
from app.schemas.modules import PresentationGenerateRequest, ResearchRequest
from app.services.exports.exporter import export_slides_to_pptx

router = APIRouter(tags=["Research, Presentations & Agent Activity"])


@router.post("/research")
async def run_research(
    payload: ResearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    execution = AgentExecution(
        user_id=current_user.id,
        user_prompt=payload.query,
        intent="research",
        selected_agents_json=["research_agent"],
        status="completed",
    )
    db.add(execution)
    db.flush()

    res = await run_research_agent(
        db,
        AgentInput(
            execution_id=execution.id,
            user_id=current_user.id,
            prompt=payload.query,
            language=payload.language,
        ),
    )
    db.add(
        AgentTask(
            execution_id=execution.id,
            agent_name=res.agent_name,
            task_type=res.task_type,
            status=res.status,
            output_json={"summary": res.summary[:1000]},
        )
    )
    db.commit()
    return {
        "execution_id": execution.id,
        "query": payload.query,
        "summary": res.summary,
        "sources": [
            {"title": c.title, "reference": c.reference, "url": c.url}
            for c in res.citations
        ],
        "warnings": res.warnings,
    }


@router.get("/research/history")
def research_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ResearchSource)
        .filter(ResearchSource.user_id == current_user.id)
        .order_by(ResearchSource.accessed_at.desc())
        .limit(40)
        .all()
    )
    return [
        {
            "id": r.id,
            "query": r.query,
            "title": r.title,
            "url": r.url,
            "publisher": r.publisher,
            "snippet": r.snippet,
            "accessed_at": r.accessed_at,
        }
        for r in rows
    ]


@router.post("/presentations/generate")
async def generate_presentation(
    payload: PresentationGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    execution = AgentExecution(
        user_id=current_user.id,
        user_prompt=payload.topic,
        intent="presentation_generation",
        selected_agents_json=["presentation_agent"],
        status="completed",
    )
    db.add(execution)
    db.flush()

    res = await run_presentation_agent(
        db,
        AgentInput(
            execution_id=execution.id,
            user_id=current_user.id,
            prompt=f"{payload.topic} ({payload.slide_count} slides)",
            language=payload.language,
            document_id=payload.document_id,
        ),
    )

    slides = res.data.get("slides") if isinstance(res.data, dict) else None
    if not slides:
        # Parse lines or construct clean slides from LLM outline
        lines = [ln.strip("-* ").strip() for ln in res.summary.splitlines() if ln.strip()]
        slides = []
        chunk_sz = max(1, len(lines) // payload.slide_count)
        for i in range(payload.slide_count):
            seg = lines[i * chunk_sz : (i + 1) * chunk_sz] or [payload.topic]
            slides.append(
                {
                    "title": seg[0][:80] if seg else f"Slide {i + 1}",
                    "bullets": seg[:4],
                    "speaker_notes": f"Explain {seg[0][:80]} clearly to the audience.",
                }
            )

    out_dir = settings.storage_path / "generated" / current_user.id
    out_dir.mkdir(parents=True, exist_ok=True)
    pptx_path = out_dir / f"{uuid.uuid4().hex}.pptx"
    export_slides_to_pptx(payload.topic, slides[: payload.slide_count], pptx_path)

    gen = GeneratedDocument(
        user_id=current_user.id,
        doc_kind="presentation",
        title=payload.topic[:200],
        format="pptx",
        content_markdown=res.summary,
        file_path=str(pptx_path),
    )
    db.add(gen)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="presentation.generate",
        target_type="generated_document",
        target_id=gen.id,
        details={"topic": payload.topic},
    )
    db.commit()
    db.refresh(gen)

    return {
        "generated_id": gen.id,
        "title": gen.title,
        "outline_markdown": res.summary,
        "slides": slides[: payload.slide_count],
        "download_url": f"/api/presentations/download/{gen.id}",
    }


@router.get("/presentations")
def list_presentations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(GeneratedDocument)
        .filter(GeneratedDocument.user_id == current_user.id, GeneratedDocument.format == "pptx")
        .order_by(GeneratedDocument.created_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "title": r.title,
            "outline_markdown": r.content_markdown,
            "created_at": r.created_at,
            "download_url": f"/api/presentations/download/{r.id}",
        }
        for r in rows
    ]


@router.get("/presentations/download/{doc_id}")
def download_presentation(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.get(GeneratedDocument, doc_id)
    if not doc or doc.user_id != current_user.id or not doc.file_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Presentation not found")
    p = Path(doc.file_path)
    if not p.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Presentation file missing")
    return FileResponse(path=str(p), filename=f"{doc.title[:40]}.pptx", media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation")


@router.get("/executions")
def list_executions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(AgentExecution)
        .filter(AgentExecution.user_id == current_user.id)
        .order_by(AgentExecution.created_at.desc())
        .limit(40)
        .all()
    )
    out = []
    for ex in rows:
        tasks = (
            db.query(AgentTask)
            .filter(AgentTask.execution_id == ex.id)
            .order_by(AgentTask.created_at.asc())
            .all()
        )
        out.append(
            {
                "id": ex.id,
                "user_prompt": ex.user_prompt,
                "intent": ex.intent,
                "selected_agents": ex.selected_agents_json,
                "status": ex.status,
                "total_duration_ms": ex.total_duration_ms,
                "created_at": ex.created_at,
                "tasks": [
                    {
                        "id": t.id,
                        "agent_name": t.agent_name,
                        "task_type": t.task_type,
                        "status": t.status,
                        "duration_ms": t.duration_ms,
                        "output_json": t.output_json,
                    }
                    for t in tasks
                ],
            }
        )
    return out
