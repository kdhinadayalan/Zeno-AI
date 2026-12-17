import json
import re
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.services.ai.factory import get_ai_provider, run_ai_completion
from app.services.ai.offline_provider import OfflineDeterministicProvider
from app.services.speech.study_notes import build_structured_study_pack


def _extract_sentences(text: str) -> List[str]:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    parts = re.split(r"(?<=[.!?।])\s+|\n+", cleaned)
    return [p.strip() for p in parts if len(p.strip()) > 12]


def _extract_action_candidates(sentences: List[str]) -> List[Dict[str, Optional[str]]]:
    triggers = ("will ", "need to", "must ", "should ", "action:", "todo", "assign", "deadline", "by friday", "by monday", "submit", "complete", "prepare")
    items: List[Dict[str, Optional[str]]] = []
    for s in sentences:
        low = s.lower()
        if any(t in low for t in triggers):
            due = None
            m_due = re.search(r"\b(by\s+[A-Za-z0-9,\s]{3,24}|tomorrow|next week|on\s+[A-Za-z0-9,\s]{3,20})\b", s, re.I)
            if m_due:
                due = m_due.group(0).strip()
            assigned = None
            m_asg = re.search(r"\b([A-Z][a-z]+)\s+(?:will|should|to)\b", s)
            if m_asg and m_asg.group(1).lower() not in ("we", "they", "you", "it", "this", "that", "everyone"):
                assigned = m_asg.group(1)
            items.append({"description": s[:240], "assigned_to": assigned, "due_date_text": due})
        if len(items) >= 8:
            break
    return items


def _deterministic_listen_analysis(
    title: str,
    category: str,
    transcript_text: str,
    language_mode: str,
) -> Dict[str, Any]:
    sentences = _extract_sentences(transcript_text)
    if not sentences:
        sentences = [transcript_text.strip() or "No transcript text available."]

    questions = [s for s in sentences if "?" in s][:6]
    decisions = [
        s for s in sentences
        if any(k in s.lower() for k in ("decided", "agreed", "approved", "confirmed", "conclude", "finalized"))
    ][:6]
    actions = _extract_action_candidates(sentences)

    overview = " ".join(sentences[:3])[:500]
    discussion_points = sentences[:6]
    key_explanations = [
        s for s in sentences
        if any(k in s.lower() for k in ("means", "is a", "refers to", "manages", "works by", "used for", "because", "example"))
    ][:5] or sentences[1:4]
    conclusion = sentences[-1] if sentences else overview

    # Extract notable capitalized/technical terms for definitions & technical-terms explanation
    tech_terms = []
    for tok in re.findall(r"\b[A-Za-z][A-Za-z0-9\-]{3,}\b", transcript_text):
        if tok.lower() not in {"this", "that", "with", "from", "have", "will", "about", "what", "when", "where", "which", "there", "their", "they", "speaker"}:
            if tok not in tech_terms:
                tech_terms.append(tok)
        if len(tech_terms) >= 8:
            break

    simple_english = (
        f"In simple words, '{title}' focuses on: {overview}\n\n"
        "Key takeaways:\n" + "\n".join(f"- {pt}" for pt in discussion_points[:4])
    )
    tamil_expl = (
        f"தமிழ் விளக்கம் ({title}):\n"
        f"இந்த {category} பதிவில் பேசப்பட்ட முக்கிய கருத்துகள்:\n"
        + "\n".join(f"• {pt}" for pt in discussion_points[:3])
        + "\n\n(குறிப்பு: முழு இயந்திர தமிழ் மொழிபெயர்ப்பிற்கு GEMINI_API_KEY அல்லது GROQ_API_KEY அமைக்கவும்.)"
    )
    bilingual_expl = f"English Summary:\n{simple_english}\n\nதமிழ் விளக்கம்:\n{tamil_expl}"
    beginner_expl = (
        f"Beginner Guide to {title}:\n"
        f"1. Core idea: {sentences[0]}\n"
        + (f"2. How it works: {sentences[1]}\n" if len(sentences) > 1 else "")
        + "3. Focus on understanding the main terms first before memorizing details."
    )
    examples_expl = (
        f"Practical Examples Based on '{title}':\n"
        + ("\n".join(f"- Grounded point: {e}" for e in key_explanations[:3]))
        + "\n- [AI-Added Illustrative Example]: Think of each topic mentioned by the speaker as a step in a real workflow so you can trace input -> process -> output."
    )
    tech_terms_expl = (
        "Key Technical Terms Found in Recording:\n"
        + "\n".join(f"- **{t}**: Mentioned in the recording context." for t in tech_terms[:6])
    )
    topic_by_topic = "\n".join(
        f"Topic {i + 1}: {s}" for i, s in enumerate(discussion_points[:5])
    )

    study_notes = build_structured_study_pack(title, transcript_text, language_mode)

    meeting_intel = {
        "agenda_summary": title,
        "main_discussion": discussion_points,
        "decisions": decisions if decisions else ["No explicit decisions detected in transcript."],
        "pending_issues": questions if questions else ["No explicit pending issues detected."],
        "action_items": actions,
        "follow_up_suggestions": [
            "Review extracted action items and confirm owners/deadlines.",
            "Share the exported summary document with participants.",
        ],
    }

    return {
        "title": title,
        "main_topic": sentences[0][:180],
        "overview": overview,
        "discussion_points": discussion_points,
        "key_explanations": key_explanations,
        "decisions": decisions,
        "qa_pairs": [{"question": q, "answer": "See transcript context around this question."} for q in questions],
        "action_items": actions,
        "conclusion": conclusion,
        "simple_explanations": {
            "simple_english": simple_english,
            "tamil": tamil_expl,
            "bilingual": bilingual_expl,
            "beginner": beginner_expl,
            "with_examples": examples_expl,
            "technical_terms": tech_terms_expl,
            "topic_by_topic": topic_by_topic,
        },
        "study_notes": study_notes,
        "meeting_intel": meeting_intel,
    }


async def analyze_transcript(
    *,
    db: Session,
    user_id: str,
    title: str,
    category: str,
    transcript_text: str,
    language_mode: str,
) -> Dict[str, Any]:
    baseline = _deterministic_listen_analysis(title, category, transcript_text, language_mode)
    provider = get_ai_provider()
    if isinstance(provider, OfflineDeterministicProvider):
        return baseline

    system_prompt = (
        "You are ZENO Listen & Explain AI. Analyze the provided transcript strictly without inventing attendees, "
        "decisions, deadlines, or facts not present in the transcript. Clearly label any illustrative examples you add as '[AI-Added]'. "
        "Return ONLY valid JSON matching the requested schema."
    )
    prompt = f"""
Recording Title: {title}
Category: {category}
Language Preference: {language_mode}

Transcript:
{transcript_text[:12000]}

Return JSON with keys:
- main_topic (string)
- overview (string)
- discussion_points (list of strings)
- key_explanations (list of strings)
- decisions (list of strings, empty if none)
- qa_pairs (list of {{"question": str, "answer": str}})
- action_items (list of {{"description": str, "assigned_to": str|null, "due_date_text": str|null}})
- conclusion (string)
- simple_explanations (object with keys: simple_english, tamil, bilingual, beginner, with_examples, technical_terms, topic_by_topic)
- study_notes (object with keys: topics, definitions, important_concepts, examples, formulas, exam_key_points, short_answer_questions, long_answer_questions, mcqs, revision_summary)
- meeting_intel (object with keys: agenda_summary, main_discussion, decisions, pending_issues, follow_up_suggestions)
"""
    try:
        resp = await run_ai_completion(
            prompt,
            system_prompt=system_prompt,
            temperature=0.2,
            max_tokens=2400,
            db=db,
            user_id=user_id,
        )
        raw = resp.text.strip()
        if raw.startswith("```"):
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.S)
        parsed = json.loads(raw)
        if isinstance(parsed, dict) and parsed.get("overview"):
            # Merge with baseline to guarantee all expected UI fields exist
            merged = dict(baseline)
            for k in (
                "main_topic",
                "overview",
                "discussion_points",
                "key_explanations",
                "decisions",
                "qa_pairs",
                "action_items",
                "conclusion",
            ):
                if k in parsed and parsed[k] is not None:
                    merged[k] = parsed[k]
            if isinstance(parsed.get("simple_explanations"), dict):
                merged["simple_explanations"].update(parsed["simple_explanations"])
            if isinstance(parsed.get("study_notes"), dict):
                merged["study_notes"].update(parsed["study_notes"])
            if isinstance(parsed.get("meeting_intel"), dict):
                merged["meeting_intel"].update(parsed["meeting_intel"])
            return merged
    except Exception:
        pass
    return baseline


def build_export_markdown(
    *,
    doc_kind: str,
    title: str,
    summary_data: Dict[str, Any],
    transcript_text: str,
    duration_seconds: float,
) -> str:
    mins = int(duration_seconds // 60)
    secs = int(duration_seconds % 60)
    lines: List[str] = [f"# {title}", f"Type: {doc_kind} | Duration: {mins}m {secs}s", ""]

    if doc_kind == "full_transcript":
        lines.extend(["## Full Transcript", transcript_text])
        return "\n".join(lines)

    if doc_kind in ("simple_summary", "meeting_minutes", "seminar_summary"):
        lines.extend([
            "## Overview",
            str(summary_data.get("overview", "")),
            "",
            "## Main Topic",
            str(summary_data.get("main_topic", "")),
            "",
            "## Key Discussion Points",
            *[f"- {p}" for p in summary_data.get("discussion_points", [])],
            "",
            "## Decisions Made",
            *[f"- {d}" for d in (summary_data.get("decisions") or ["No explicit decisions recorded."])],
            "",
            "## Action Items",
            *[
                f"- {a.get('description')} (Owner: {a.get('assigned_to') or 'Unassigned'}, Due: {a.get('due_date_text') or 'Not specified'})"
                for a in (summary_data.get("action_items") or [])
            ],
            "",
            "## Conclusion",
            str(summary_data.get("conclusion", "")),
        ])
        return "\n".join(lines)

    if doc_kind == "executive_proposal":
        lines.extend([
            "## Executive Brief & Client Proposal Draft",
            str(summary_data.get("overview", "")),
            "",
            "## Scope & Key Discussion Points",
            *[f"- {p}" for p in summary_data.get("discussion_points", [])],
            "",
            "## Agreed Decisions & Deliverables",
            *[f"- {d}" for d in (summary_data.get("decisions") or ["Pending client confirmation."])],
            "",
            "## Proposed Next Steps & Timeline",
            *[
                f"- {a.get('description')} (Owner: {a.get('assigned_to') or 'Team'} | Target: {a.get('due_date_text') or 'TBD'})"
                for a in (summary_data.get("action_items") or [])
            ],
            "",
            "## Closing",
            str(summary_data.get("conclusion", "")),
        ])
        return "\n".join(lines)

    if doc_kind == "followup_email_draft":
        lines.extend([
            f"Subject: Follow-up & Action Items — {title}",
            "",
            "Dear Team / Client,",
            "",
            f"Thank you for joining the session on {title}. Here is a concise summary:",
            str(summary_data.get("overview", "")),
            "",
            "Key Action Items:",
            *[
                f"- {a.get('description')} (Owner: {a.get('assigned_to') or 'TBD'}, Due: {a.get('due_date_text') or 'TBD'})"
                for a in (summary_data.get("action_items") or [])
            ],
            "",
            "Please reply if any updates or corrections are needed.",
            "",
            "Best regards,",
            "Prepared by ZENO AI (Review before sending)",
        ])
        return "\n".join(lines)

    if doc_kind == "action_item_report":
        lines.append("## Action Item Report")
        items = summary_data.get("action_items") or []
        if not items:
            lines.append("- No explicit action items detected in the transcript.")
        for a in items:
            lines.append(
                f"- {a.get('description')} | Assigned: {a.get('assigned_to') or 'Unassigned'} | Due: {a.get('due_date_text') or 'Not mentioned'}"
            )
        return "\n".join(lines)

    # classroom_lecture_notes / topic_study_notes
    notes = summary_data.get("study_notes") or {}
    lines.extend([
        "## Revision Summary",
        str(notes.get("revision_summary") or summary_data.get("overview", "")),
        "",
        "## Simple Explanation",
        str((summary_data.get("simple_explanations") or {}).get("simple_english", "")),
        "",
        "## Tamil Explanation",
        str((summary_data.get("simple_explanations") or {}).get("tamil", "")),
        "",
        "## Exam Key Points",
        *[f"- {p}" for p in notes.get("exam_key_points", summary_data.get("discussion_points", []))],
        "",
        "## Short-Answer Questions",
        *[f"- **Q:** {q.get('question')}\n  **A:** {q.get('answer')}" for q in notes.get("short_answer_questions", [])],
        "",
        "## MCQs",
        *[
            f"- **Q:** {m.get('question')} (Answer: {m.get('answer')})"
            for m in notes.get("mcqs", [])
        ],
    ])
    return "\n".join(lines)
