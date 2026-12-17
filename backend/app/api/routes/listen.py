from pathlib import Path
import re
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.config import get_settings
from app.core.deps import get_current_user
from app.core.validation import validate_media_magic_bytes, wrap_untrusted_evidence
from app.database.base import get_db
from app.models.entities import (
    ActionItem,
    Approval,
    GeneratedDocument,
    MeetingSummary,
    Recording,
    Task,
    Transcript,
    TranscriptSegment,
    User,
)
from app.services.ai.factory import run_ai_completion
from app.services.exports.exporter import (
    export_markdown_to_docx,
    export_markdown_to_pdf,
    export_markdown_to_txt,
)
from app.services.speech.listen_engine import analyze_transcript, build_export_markdown
from app.services.speech.transcriber import build_segments_from_text, transcribe_media_file

router = APIRouter(prefix="/listen", tags=["ZENO Listen & Explain"])

ALLOWED_MEDIA_EXTS = {
    ".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac", ".aac",
    ".mp4", ".mkv", ".mov", ".avi",
    ".txt", ".md", ".srt", ".vtt",
}


class LiveRecordingRequest(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    category: str = Field(default="meeting", pattern="^(meeting|lecture|seminar|workshop|interview|discussion)$")
    language_mode: str = Field(default="en", pattern="^(en|ta|ta-en|auto)$")
    duration_seconds: float = Field(default=0.0, ge=0.0)
    consent_confirmed: bool
    transcript_text: str = Field(min_length=1, max_length=100000)


class RecordingRenameRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=240)
    category: Optional[str] = Field(default=None, pattern="^(meeting|lecture|seminar|workshop|interview|discussion)$")


class TranscriptUpdateRequest(BaseModel):
    full_text: str = Field(min_length=1, max_length=150000)
    reanalyze: bool = True


class RecordingAskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    language: str = Field(default="en", pattern="^(en|ta|ta-en|auto)$")


class ExportDocumentRequest(BaseModel):
    doc_kind: str = Field(
        default="simple_summary",
        pattern="^(simple_summary|meeting_minutes|classroom_lecture_notes|seminar_summary|topic_study_notes|action_item_report|full_transcript|executive_proposal|followup_email_draft)$",
    )
    format: str = Field(default="docx", pattern="^(docx|pdf|txt)$")
    title: Optional[str] = None
    custom_markdown: Optional[str] = None


def _persist_analysis(
    db: Session,
    rec: Recording,
    user_id: str,
    analysis: dict,
) -> MeetingSummary:
    # Remove previous summaries/open auto-extracted action items before saving fresh analysis
    db.query(MeetingSummary).filter(MeetingSummary.recording_id == rec.id).delete()
    db.query(ActionItem).filter(ActionItem.recording_id == rec.id, ActionItem.linked_task_id.is_(None)).delete()

    summary = MeetingSummary(
        recording_id=rec.id,
        title=rec.title,
        main_topic=str(analysis.get("main_topic", ""))[:290],
        overview=str(analysis.get("overview", "")),
        discussion_points_json=analysis.get("discussion_points") or [],
        key_explanations_json=analysis.get("key_explanations") or [],
        decisions_json=analysis.get("decisions") or [],
        qa_pairs_json=analysis.get("qa_pairs") or [],
        conclusion=str(analysis.get("conclusion", "")),
        simple_explanations_json=analysis.get("simple_explanations") or {},
        study_notes_json=analysis.get("study_notes") or {},
        meeting_intel_json=analysis.get("meeting_intel") or {},
    )
    db.add(summary)

    for item in analysis.get("action_items") or []:
        desc = str(item.get("description") or "").strip()
        if not desc:
            continue
        db.add(
            ActionItem(
                recording_id=rec.id,
                user_id=user_id,
                description=desc,
                assigned_to=item.get("assigned_to"),
                due_date_text=item.get("due_date_text"),
                status="open",
            )
        )
    db.flush()
    return summary


def _serialize_recording(rec: Recording) -> dict:
    has_audio = bool(rec.file_path and Path(rec.file_path).exists() and Path(rec.file_path).suffix.lower() not in (".txt", ".md", ".srt", ".vtt"))
    return {
        "id": rec.id,
        "title": rec.title,
        "category": rec.category,
        "source_type": rec.source_type,
        "language_mode": rec.language_mode,
        "duration_seconds": rec.duration_seconds,
        "status": rec.status,
        "consent_confirmed": rec.consent_confirmed,
        "has_audio": has_audio,
        "recorded_at": rec.recorded_at,
        "created_at": rec.created_at,
    }


@router.post("/recordings", status_code=status.HTTP_201_CREATED)
async def upload_recording(
    file: UploadFile = File(...),
    title: str = Form(...),
    category: str = Form("meeting"),
    source_type: str = Form("audio_upload"),
    language_mode: str = Form("en"),
    consent_confirmed: bool = Form(False),
    duration_seconds: float = Form(0.0),
    live_transcript: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not consent_confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Participant recording consent confirmation is required before saving.",
        )

    settings = get_settings()
    orig_name = Path(file.filename or "recording.webm").name
    ext = Path(orig_name).suffix.lower() or ".webm"
    if ext not in ALLOWED_MEDIA_EXTS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported media format '{ext}'.")

    raw_bytes = await file.read()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(raw_bytes) > max_bytes:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Media file exceeds upload limit.")
    if not validate_media_magic_bytes(ext, raw_bytes):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"File contents do not match '{ext}' media format.")

    rec_dir = settings.storage_path / "recordings" / current_user.id
    rec_dir.mkdir(parents=True, exist_ok=True)
    saved_path = rec_dir / f"{uuid.uuid4().hex}{ext}"
    saved_path.write_bytes(raw_bytes)

    rec = Recording(
        user_id=current_user.id,
        title=title.strip()[:240],
        category=category,
        source_type=source_type,
        language_mode=language_mode,
        file_path=str(saved_path),
        mime_type=file.content_type or "audio/webm",
        duration_seconds=duration_seconds,
        status="processing",
        consent_confirmed=True,
    )
    db.add(rec)
    db.flush()

    tr_res = await transcribe_media_file(
        saved_path,
        language_mode=language_mode,
        supplied_live_transcript=live_transcript,
    )
    if tr_res.duration_seconds > 0:
        rec.duration_seconds = tr_res.duration_seconds

    transcript = Transcript(
        recording_id=rec.id,
        full_text=tr_res.full_text,
        language_detected=tr_res.language_detected,
        provider=tr_res.provider,
        word_count=len(tr_res.full_text.split()),
        has_uncertain_segments=any(s.is_uncertain for s in tr_res.segments),
    )
    db.add(transcript)
    db.flush()

    for s in tr_res.segments:
        db.add(
            TranscriptSegment(
                transcript_id=transcript.id,
                segment_index=s.segment_index,
                start_seconds=s.start_seconds,
                end_seconds=s.end_seconds,
                speaker_label=s.speaker_label,
                text=s.text,
                confidence=s.confidence,
                is_uncertain=s.is_uncertain,
            )
        )

    analysis = await analyze_transcript(
        db=db,
        user_id=current_user.id,
        title=rec.title,
        category=rec.category,
        transcript_text=tr_res.full_text,
        language_mode=language_mode,
    )
    _persist_analysis(db, rec, current_user.id, analysis)
    rec.status = "processed"

    record_audit_log(
        db,
        actor_id=current_user.id,
        action="listen.recording_create",
        target_type="recording",
        target_id=rec.id,
        details={"category": rec.category, "source_type": rec.source_type, "provider": tr_res.provider},
    )
    db.commit()
    db.refresh(rec)
    return _serialize_recording(rec)


@router.post("/recordings/live", status_code=status.HTTP_201_CREATED)
async def save_live_transcript_recording(
    payload: LiveRecordingRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.consent_confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Participant recording consent confirmation is required.",
        )

    rec = Recording(
        user_id=current_user.id,
        title=payload.title.strip(),
        category=payload.category,
        source_type="live_mic",
        language_mode=payload.language_mode,
        duration_seconds=payload.duration_seconds,
        status="processed",
        consent_confirmed=True,
    )
    db.add(rec)
    db.flush()

    segs = build_segments_from_text(payload.transcript_text, total_duration=payload.duration_seconds)
    transcript = Transcript(
        recording_id=rec.id,
        full_text=payload.transcript_text.strip(),
        language_detected=payload.language_mode,
        provider="live_speech_recognition",
        word_count=len(payload.transcript_text.split()),
        has_uncertain_segments=any(s.is_uncertain for s in segs),
    )
    db.add(transcript)
    db.flush()
    for s in segs:
        db.add(
            TranscriptSegment(
                transcript_id=transcript.id,
                segment_index=s.segment_index,
                start_seconds=s.start_seconds,
                end_seconds=s.end_seconds,
                speaker_label=s.speaker_label,
                text=s.text,
                confidence=s.confidence,
                is_uncertain=s.is_uncertain,
            )
        )

    analysis = await analyze_transcript(
        db=db,
        user_id=current_user.id,
        title=rec.title,
        category=rec.category,
        transcript_text=transcript.full_text,
        language_mode=payload.language_mode,
    )
    _persist_analysis(db, rec, current_user.id, analysis)

    record_audit_log(
        db,
        actor_id=current_user.id,
        action="listen.live_save",
        target_type="recording",
        target_id=rec.id,
        details={"category": rec.category},
    )
    db.commit()
    db.refresh(rec)
    return _serialize_recording(rec)


@router.get("/recordings")
def list_recordings(
    category: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Recording).filter(Recording.user_id == current_user.id)
    if category:
        q = q.filter(Recording.category == category)
    if search:
        q = q.filter(Recording.title.ilike(f"%{search.strip()}%"))
    recs = q.order_by(Recording.created_at.desc()).all()
    return [_serialize_recording(r) for r in recs]


@router.get("/recordings/{rec_id}")
def get_recording_detail(
    rec_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.get(Recording, rec_id)
    if not rec or rec.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording not found")

    tr = rec.transcript
    segs = (
        db.query(TranscriptSegment)
        .filter(TranscriptSegment.transcript_id == tr.id)
        .order_by(TranscriptSegment.segment_index.asc())
        .all()
        if tr
        else []
    )
    summary = (
        db.query(MeetingSummary)
        .filter(MeetingSummary.recording_id == rec.id)
        .order_by(MeetingSummary.created_at.desc())
        .first()
    )
    actions = (
        db.query(ActionItem)
        .filter(ActionItem.recording_id == rec.id)
        .order_by(ActionItem.created_at.asc())
        .all()
    )
    docs = (
        db.query(GeneratedDocument)
        .filter(GeneratedDocument.recording_id == rec.id)
        .order_by(GeneratedDocument.created_at.desc())
        .all()
    )

    return {
        "recording": _serialize_recording(rec),
        "transcript": {
            "id": tr.id,
            "recording_id": tr.recording_id,
            "full_text": tr.full_text,
            "language_detected": tr.language_detected,
            "provider": tr.provider,
            "word_count": tr.word_count,
            "has_uncertain_segments": tr.has_uncertain_segments,
            "segments": [
                {
                    "id": s.id,
                    "segment_index": s.segment_index,
                    "start_seconds": s.start_seconds,
                    "end_seconds": s.end_seconds,
                    "speaker_label": s.speaker_label,
                    "text": s.text,
                    "confidence": s.confidence,
                    "is_uncertain": s.is_uncertain,
                }
                for s in segs
            ],
        } if tr else None,
        "summary": {
            "id": summary.id,
            "recording_id": summary.recording_id,
            "title": summary.title,
            "main_topic": summary.main_topic,
            "overview": summary.overview,
            "discussion_points_json": summary.discussion_points_json,
            "key_explanations_json": summary.key_explanations_json,
            "decisions_json": summary.decisions_json,
            "qa_pairs_json": summary.qa_pairs_json,
            "conclusion": summary.conclusion,
            "simple_explanations_json": summary.simple_explanations_json,
            "study_notes_json": summary.study_notes_json,
            "meeting_intel_json": summary.meeting_intel_json,
        } if summary else None,
        "action_items": [
            {
                "id": a.id,
                "recording_id": a.recording_id,
                "description": a.description,
                "assigned_to": a.assigned_to,
                "due_date_text": a.due_date_text,
                "status": a.status,
                "linked_task_id": a.linked_task_id,
            }
            for a in actions
        ],
        "generated_documents": [
            {
                "id": d.id,
                "recording_id": d.recording_id,
                "doc_kind": d.doc_kind,
                "title": d.title,
                "format": d.format,
                "content_markdown": d.content_markdown,
                "created_at": d.created_at,
            }
            for d in docs
        ],
    }


@router.get("/recordings/{rec_id}/audio")
def stream_recording_audio(
    rec_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.get(Recording, rec_id)
    if not rec or rec.user_id != current_user.id or not rec.file_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audio file not found")
    p = Path(rec.file_path)
    if not p.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audio file missing")
    return FileResponse(path=str(p), media_type=rec.mime_type or "audio/webm")


@router.patch("/recordings/{rec_id}")
def update_recording(
    rec_id: str,
    payload: RecordingRenameRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.get(Recording, rec_id)
    if not rec or rec.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording not found")
    if payload.title:
        rec.title = payload.title.strip()
    if payload.category:
        rec.category = payload.category
    db.commit()
    db.refresh(rec)
    return _serialize_recording(rec)


@router.delete("/recordings/{rec_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_recording(
    rec_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.get(Recording, rec_id)
    if not rec or rec.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording not found")
    if rec.file_path:
        try:
            Path(rec.file_path).unlink(missing_ok=True)
        except Exception:
            pass
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="listen.recording_delete",
        target_type="recording",
        target_id=rec.id,
        details={"title": rec.title},
    )
    db.delete(rec)
    db.commit()


@router.put("/recordings/{rec_id}/transcript")
async def update_transcript(
    rec_id: str,
    payload: TranscriptUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.get(Recording, rec_id)
    if not rec or rec.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording not found")

    tr = rec.transcript
    if not tr:
        tr = Transcript(recording_id=rec.id)
        db.add(tr)
        db.flush()

    tr.full_text = payload.full_text.strip()
    tr.provider = "manual_edited"
    tr.word_count = len(tr.full_text.split())

    db.query(TranscriptSegment).filter(TranscriptSegment.transcript_id == tr.id).delete()
    segs = build_segments_from_text(tr.full_text, total_duration=rec.duration_seconds)
    tr.has_uncertain_segments = any(s.is_uncertain for s in segs)
    for s in segs:
        db.add(
            TranscriptSegment(
                transcript_id=tr.id,
                segment_index=s.segment_index,
                start_seconds=s.start_seconds,
                end_seconds=s.end_seconds,
                speaker_label=s.speaker_label,
                text=s.text,
                confidence=s.confidence,
                is_uncertain=s.is_uncertain,
            )
        )

    if payload.reanalyze:
        analysis = await analyze_transcript(
            db=db,
            user_id=current_user.id,
            title=rec.title,
            category=rec.category,
            transcript_text=tr.full_text,
            language_mode=rec.language_mode,
        )
        _persist_analysis(db, rec, current_user.id, analysis)

    db.commit()
    return {"status": "updated", "word_count": tr.word_count, "segments_count": len(segs)}


@router.post("/recordings/{rec_id}/reanalyze")
async def reanalyze_recording(
    rec_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.get(Recording, rec_id)
    if not rec or rec.user_id != current_user.id or not rec.transcript:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording or transcript not found")

    analysis = await analyze_transcript(
        db=db,
        user_id=current_user.id,
        title=rec.title,
        category=rec.category,
        transcript_text=rec.transcript.full_text,
        language_mode=rec.language_mode,
    )
    summary = _persist_analysis(db, rec, current_user.id, analysis)
    db.commit()
    return {"status": "reanalyzed", "summary_id": summary.id}


@router.post("/recordings/{rec_id}/ask")
async def ask_about_recording(
    rec_id: str,
    payload: RecordingAskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.get(Recording, rec_id)
    if not rec or rec.user_id != current_user.id or not rec.transcript:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording or transcript not found")

    segs = (
        db.query(TranscriptSegment)
        .filter(TranscriptSegment.transcript_id == rec.transcript.id)
        .order_by(TranscriptSegment.segment_index.asc())
        .all()
    )
    q_words = set(re.findall(r"[\w\u0B80-\u0BFF]{2,}", payload.question.lower()))
    ranked = sorted(
        segs,
        key=lambda s: sum(1 for w in q_words if w in s.text.lower()),
        reverse=True,
    )[:6]
    if not ranked:
        ranked = segs[:5]

    refs = []
    ev_lines = []
    for s in ranked:
        ts = f"{int(s.start_seconds // 60):02d}:{int(s.start_seconds % 60):02d}"
        refs.append({"timestamp": ts, "speaker": s.speaker_label, "excerpt": s.text[:160]})
        ev_lines.append(f"[{ts}] {s.speaker_label}: {s.text}")

    resp = await run_ai_completion(
        f"Recording Title: {rec.title}\nQuestion: {payload.question}\nLanguage: {payload.language}\n\n"
        f"Transcript Evidence:\n" + "\n".join(ev_lines) + "\n\n"
        "Answer accurately using the transcript evidence and include timestamp citations like [MM:SS].",
        system_prompt="You are ZENO Listen & Explain Q&A assistant. Ground answers in the transcript and do not fabricate facts.",
        db=db,
        user_id=current_user.id,
    )
    db.commit()
    return {
        "answer": resp.text,
        "references": refs,
        "provider": resp.provider,
    }


@router.post("/recordings/{rec_id}/export")
def export_recording_document(
    rec_id: str,
    payload: ExportDocumentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.get(Recording, rec_id)
    if not rec or rec.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording not found")

    summary = (
        db.query(MeetingSummary)
        .filter(MeetingSummary.recording_id == rec.id)
        .order_by(MeetingSummary.created_at.desc())
        .first()
    )
    actions = db.query(ActionItem).filter(ActionItem.recording_id == rec.id).all()
    summary_dict = {
        "main_topic": summary.main_topic if summary else "",
        "overview": summary.overview if summary else "",
        "discussion_points": summary.discussion_points_json if summary else [],
        "decisions": summary.decisions_json if summary else [],
        "conclusion": summary.conclusion if summary else "",
        "simple_explanations": summary.simple_explanations_json if summary else {},
        "study_notes": summary.study_notes_json if summary else {},
        "action_items": [
            {"description": a.description, "assigned_to": a.assigned_to, "due_date_text": a.due_date_text}
            for a in actions
        ],
    }

    doc_title = (payload.title or f"{rec.title} - {payload.doc_kind.replace('_', ' ').title()}").strip()
    markdown = payload.custom_markdown or build_export_markdown(
        doc_kind=payload.doc_kind,
        title=doc_title,
        summary_data=summary_dict,
        transcript_text=rec.transcript.full_text if rec.transcript else "",
        duration_seconds=rec.duration_seconds,
    )

    settings = get_settings()
    out_dir = settings.storage_path / "generated" / current_user.id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{uuid.uuid4().hex}.{payload.format}"

    if payload.format == "txt":
        export_markdown_to_txt(markdown, out_path)
    elif payload.format == "docx":
        export_markdown_to_docx(doc_title, markdown, out_path)
    else:
        export_markdown_to_pdf(doc_title, markdown, out_path)

    gen = GeneratedDocument(
        user_id=current_user.id,
        recording_id=rec.id,
        doc_kind=payload.doc_kind,
        title=doc_title[:240],
        format=payload.format,
        content_markdown=markdown,
        file_path=str(out_path),
    )
    db.add(gen)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="listen.document_export",
        target_type="generated_document",
        target_id=gen.id,
        details={"format": payload.format, "doc_kind": payload.doc_kind},
    )
    db.commit()
    db.refresh(gen)

    return {
        "id": gen.id,
        "title": gen.title,
        "format": gen.format,
        "doc_kind": gen.doc_kind,
        "content_markdown": gen.content_markdown,
        "download_url": f"/api/listen/documents/{gen.id}/download",
    }


@router.get("/documents/{doc_id}/download")
def download_generated_doc(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    gen = db.get(GeneratedDocument, doc_id)
    if not gen or gen.user_id != current_user.id or not gen.file_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Generated document not found")
    p = Path(gen.file_path)
    if not p.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exported file missing")

    media_types = {
        "txt": "text/plain; charset=utf-8",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "pdf": "application/pdf",
    }
    safe_name = re.sub(r"[^A-Za-z0-9\-_ ]+", "", gen.title)[:50].strip() or "zeno-export"
    return FileResponse(
        path=str(p),
        filename=f"{safe_name}.{gen.format}",
        media_type=media_types.get(gen.format, "application/octet-stream"),
    )


@router.post("/action-items/{item_id}/convert-task")
def convert_action_item_to_task(
    item_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.get(ActionItem, item_id)
    if not item or item.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found")
    if item.linked_task_id:
        return {"task_id": item.linked_task_id, "already_linked": True}

    task = Task(
        user_id=current_user.id,
        title=item.description[:200],
        description=f"From Listen & Explain recording. Assigned: {item.assigned_to or 'Unassigned'} | Due: {item.due_date_text or 'N/A'}",
        status="todo",
        priority="medium",
    )
    db.add(task)
    db.flush()
    item.linked_task_id = task.id
    item.status = "converted"
    db.commit()
    return {"task_id": task.id, "already_linked": False}


@router.post("/recordings/{rec_id}/propose-followup")
def propose_meeting_followup_email(
    rec_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Creates a Human-in-the-Loop Approval proposal for a post-meeting follow-up email draft."""
    rec = db.get(Recording, rec_id)
    if not rec or rec.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording not found")

    summary = (
        db.query(MeetingSummary)
        .filter(MeetingSummary.recording_id == rec.id)
        .order_by(MeetingSummary.created_at.desc())
        .first()
    )
    actions = db.query(ActionItem).filter(ActionItem.recording_id == rec.id).all()
    draft_md = build_export_markdown(
        doc_kind="followup_email_draft",
        title=rec.title,
        summary_data={
            "overview": summary.overview if summary else "",
            "action_items": [
                {"description": a.description, "assigned_to": a.assigned_to, "due_date_text": a.due_date_text}
                for a in actions
            ],
        },
        transcript_text=rec.transcript.full_text if rec.transcript else "",
        duration_seconds=rec.duration_seconds,
    )
    app_row = Approval(
        user_id=current_user.id,
        action_type="send_email_draft",
        summary=f"Approve Follow-Up Email Draft: {rec.title[:75]}",
        payload_json={"recording_id": rec.id, "title": rec.title, "draft_body": draft_md},
        status="pending",
    )
    db.add(app_row)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="listen.propose_followup",
        target_type="approval",
        target_id=app_row.id,
        details={"recording_id": rec.id},
    )
    db.commit()
    db.refresh(app_row)
    return {"approval_id": app_row.id, "status": app_row.status, "draft_preview": draft_md}
