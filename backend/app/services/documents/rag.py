import math
import re
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.entities import Document, DocumentChunk
from app.services.ai.factory import run_ai_embedding
from app.services.ai.offline_provider import cosine_similarity

_TOKEN_RE = re.compile(r"[\w\u0B80-\u0BFF]{2,}")


def _tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(text.lower())


def _bm25_scores(query: str, corpus_texts: List[str], k1: float = 1.5, b: float = 0.75) -> List[float]:
    if not corpus_texts:
        return []
    q_tokens = _tokenize(query)
    if not q_tokens:
        return [0.0] * len(corpus_texts)

    docs_tokens = [_tokenize(t) for t in corpus_texts]
    avgdl = sum(len(dt) for dt in docs_tokens) / max(1, len(docs_tokens))
    n_docs = len(docs_tokens)

    df: Dict[str, int] = {}
    for dt in docs_tokens:
        for tok in set(dt):
            df[tok] = df.get(tok, 0) + 1

    scores: List[float] = []
    for dt in docs_tokens:
        dl = len(dt)
        tf: Dict[str, int] = {}
        for tok in dt:
            tf[tok] = tf.get(tok, 0) + 1
        s = 0.0
        for q in q_tokens:
            if q not in tf:
                continue
            n_q = df.get(q, 0)
            idf = math.log(1.0 + (n_docs - n_q + 0.5) / (n_q + 0.5))
            freq = tf[q]
            denom = freq + k1 * (1.0 - b + b * (dl / max(1.0, avgdl)))
            s += idf * ((freq * (k1 + 1.0)) / max(1e-6, denom))
        scores.append(s)
    return scores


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
    if not rows:
        return []

    bm25_list = _bm25_scores(query, [c.chunk_text for c, _ in rows])
    vec_list = [cosine_similarity(q_vec, c.embedding_json or []) for c, _ in rows]

    # Reciprocal Rank Fusion (RRF) combining BM25 lexical rank + vector cosine rank
    n = len(rows)
    bm25_order = sorted(range(n), key=lambda i: bm25_list[i], reverse=True)
    vec_order = sorted(range(n), key=lambda i: vec_list[i], reverse=True)

    bm25_rank = {idx: r + 1 for r, idx in enumerate(bm25_order)}
    vec_rank = {idx: r + 1 for r, idx in enumerate(vec_order)}

    k_rrf = 60.0
    scored: List[Tuple[DocumentChunk, Document, float]] = []
    for i, (chunk, doc) in enumerate(rows):
        rrf_score = (1.0 / (k_rrf + bm25_rank[i])) + (1.0 / (k_rrf + vec_rank[i]))
        # Boost slightly when exact lexical overlap or vector match is strong
        combined = rrf_score + 0.15 * min(1.0, bm25_list[i] / 5.0) + 0.15 * max(0.0, vec_list[i])
        scored.append((chunk, doc, round(combined, 4)))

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
