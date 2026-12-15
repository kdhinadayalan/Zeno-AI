from typing import Any, Dict, List
import re


def build_structured_study_pack(title: str, source_text: str, language: str = "en") -> Dict[str, Any]:
    """Shared deterministic study-notes & viva/MCQ generator used by both Education Agent and Listen & Explain."""
    cleaned = re.sub(r"\s+", " ", source_text).strip()
    sentences = [s.strip() for s in re.split(r"(?<=[.!?।])\s+|\n+", cleaned) if len(s.strip()) > 12]
    if not sentences:
        sentences = [cleaned or title]

    overview = " ".join(sentences[:3])[:500]
    discussion_points = sentences[:6]
    key_explanations = [
        s for s in sentences
        if any(k in s.lower() for k in ("means", "is a", "refers to", "manages", "works by", "used for", "because", "example"))
    ][:5] or sentences[1:4]

    tech_terms: List[str] = []
    for tok in re.findall(r"\b[A-Za-z][A-Za-z0-9\-]{3,}\b", source_text):
        if tok.lower() not in {"this", "that", "with", "from", "have", "will", "about", "what", "when", "where", "which", "there", "their", "they", "speaker"}:
            if tok not in tech_terms:
                tech_terms.append(tok)
        if len(tech_terms) >= 8:
            break

    return {
        "topics": [{"topic": f"Section {i + 1}", "summary": s} for i, s in enumerate(discussion_points[:5])],
        "definitions": [
            {"term": t, "definition": f"Concept referenced in source: {sentences[0][:120]} [Grounded]"}
            for t in tech_terms[:5]
        ],
        "important_concepts": discussion_points[:5],
        "examples": key_explanations[:3],
        "formulas": [s for s in sentences if "=" in s][:4],
        "exam_key_points": discussion_points[:5],
        "short_answer_questions": [
            {"question": f"Briefly explain: {pt[:90]}?", "answer": pt}
            for pt in discussion_points[:3]
        ],
        "long_answer_questions": [
            {"question": f"Discuss the core concepts covered in '{title}' in detail.", "answer": overview}
        ],
        "mcqs": [
            {
                "question": f"Which of the following is directly supported by '{title}'?",
                "options": [
                    discussion_points[0][:90],
                    "Unrelated hardware overclocking only",
                    "None of the above topics",
                    "External unrelated finance logs",
                ],
                "answer": discussion_points[0][:90],
            }
        ],
        "revision_summary": f"{title}: {overview}",
        "language": language,
        "ai_added_note": "Explanations tagged [AI-Added] are supplementary; primary points are extracted from source material.",
    }
