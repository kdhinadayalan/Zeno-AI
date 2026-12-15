from pathlib import Path
import uuid
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.agents.contracts import AgentInput
from app.agents.specialists import run_document_agent
from app.core.audit import record_audit_log
from app.core.config import get_settings
from app.core.deps import get_current_user
from app.core.validation import validate_document_magic_bytes
from app.database.base import get_db
from app.models.entities import AgentExecution, Document, DocumentChunk, User
from app.schemas.modules import DocumentAskRequest, DocumentOut
from app.services.ai.factory import run_ai_embedding
from app.services.documents.parser import chunk_sections, parse_document_file

router = APIRouter(tags=["Documents & RAG"])

ALLOWED_DOC_EXTS = {".pdf", ".docx", ".pptx", ".xlsx", ".xlsm", ".txt", ".md", ".csv"}


@router.post("/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    orig_name = Path(file.filename or "document.txt").name
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_DOC_EXTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_DOC_EXTS))}",
        )

    raw_bytes = await file.read()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB limit.",
        )
    if not validate_document_magic_bytes(ext, raw_bytes):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File contents do not match declared '{ext}' document signature.",
        )

    user_dir = settings.storage_path / "uploads" / current_user.id
    user_dir.mkdir(parents=True, exist_ok=True)
    saved_path = user_dir / f"{uuid.uuid4().hex}{ext}"
    saved_path.write_bytes(raw_bytes)

    doc = Document(
        owner_user_id=current_user.id,
        filename=orig_name,
        storage_path=str(saved_path),
        mime_type=file.content_type or "application/octet-stream",
        size_bytes=len(raw_bytes),
        status="processing",
    )
    db.add(doc)
    db.flush()

    try:
        sections, page_count = parse_document_file(saved_path, doc.mime_type)
        chunks = chunk_sections(sections)
        for idx, ch in enumerate(chunks):
            vec = await run_ai_embedding(ch.text)
            db.add(
                DocumentChunk(
                    document_id=doc.id,
                    chunk_index=idx,
                    chunk_text=ch.text,
                    embedding_json=vec,
                    page_no=ch.page_no,
                    slide_no=ch.slide_no,
                    sheet_name=ch.sheet_name,
                )
            )
        doc.page_count = page_count
        doc.status = "indexed"
        doc.summary_text = (sections[0].text[:450] if sections else "No extractable text found.")
    except Exception as exc:
        doc.status = "failed"
        doc.error_message = str(exc)

    record_audit_log(
        db,
        actor_id=current_user.id,
        action="document.upload",
        target_type="document",
        target_id=doc.id,
        details={"filename": orig_name, "status": doc.status},
    )
    db.commit()
    db.refresh(doc)
    return doc


@router.get("/documents", response_model=List[DocumentOut])
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Document)
        .filter(Document.owner_user_id == current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )


@router.post("/documents/{doc_id}/ask")
async def ask_document(
    doc_id: str,
    payload: DocumentAskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.get(Document, doc_id)
    if not doc or doc.owner_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    execution = AgentExecution(
        user_id=current_user.id,
        user_prompt=payload.question,
        intent="document_qa",
        selected_agents_json=["document_agent"],
        status="completed",
    )
    db.add(execution)
    db.flush()

    res = await run_document_agent(
        db,
        AgentInput(
            execution_id=execution.id,
            user_id=current_user.id,
            prompt=payload.question,
            language=payload.language,
            document_id=doc.id,
        ),
    )
    db.commit()
    return {
        "document_id": doc.id,
        "filename": doc.filename,
        "answer": res.summary,
        "citations": [
            {"source_type": c.source_type, "title": c.title, "reference": c.reference}
            for c in res.citations
        ],
    }


@router.delete("/documents/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.get(Document, doc_id)
    if not doc or doc.owner_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    try:
        Path(doc.storage_path).unlink(missing_ok=True)
    except Exception:
        pass
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="document.delete",
        target_type="document",
        target_id=doc.id,
        details={"filename": doc.filename},
    )
    db.delete(doc)
    db.commit()
