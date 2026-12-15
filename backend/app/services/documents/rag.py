import re
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.entities import Document, DocumentChunk
from app.services.ai.factory import run_ai_embedding
from app.services.ai.offline_provider import cosine_similarity


def _keyword_score(query: str, text: str) -> float:
    q_words = set(re.findall(r"[\w\u0B80-\u0BFF]{2,}", query.lower()))
    if not q_words:
        return 0.0
    t_lower = text.lower()
    hits = sum(1 for w in q_words if w in t_lower)
    return hits / len(q_words)


async def retrieve_relevant_chunks(
    db: Session,
    *,
    user_id: str,
    query: str,
    document_id: Optional[str] = None,
    top_k: int = 5,
) -> List[Tuple[DocumentChunk, Document, float]]:
    q_vec = await run_ai_embedding(query)

    q = (
        db.query(DocumentChunk, Document)
        .join(Document, Document.id == DocumentChunk.document_id)
        .filter(Document.owner_user_id == user_id)
    )
    if document_id:
        q = q.filter(Document.id == document_id)

    rows = q.all()
    scored: List[Tuple[DocumentChunk, Document, float]] = []
    for chunk, doc in rows:
        vec_sim = cosine_similarity(q_vec, chunk.embedding_json or [])
        kw_sim = _keyword_score(query, chunk.chunk_text)
        score = 0.65 * vec_sim + 0.35 * kw_sim
        scored.append((chunk, doc, score))

    scored.sort(key=lambda item: item[2], reverse=True)
    return scored[:top_k]


def format_chunk_reference(chunk: DocumentChunk, doc: Document) -> str:
    loc = []
    if chunk.page_no is not None:
        loc.append(f"p.{chunk.page_no}")
    if chunk.slide_no is not None:
        loc.append(f"slide {chunk.slide_no}")
    if chunk.sheet_name:
        loc.append(f"sheet '{chunk.sheet_name}'")
    loc_str = ", ".join(loc) if loc else f"chunk {chunk.chunk_index + 1}"
    return f"{doc.filename} ({loc_str})"
