import hashlib
import math
import re
from typing import List

from app.services.ai.base import AIResponse, BaseAIProvider


def deterministic_embed(text: str, dim: int = 128) -> List[float]:
    """Lightweight CPU-only semantic hash embedding (word + trigram hashing).
    Requires zero external ML models or API keys and works well on 8 GB RAM laptops.
    """
    vec = [0.0] * dim
    cleaned = re.sub(r"[^\w\u0B80-\u0BFF\s]", " ", text.lower())
    tokens = [t for t in cleaned.split() if len(t) > 1]
    if not tokens:
        return vec

    features: List[str] = list(tokens)
    for tok in tokens:
        if len(tok) >= 3:
            for i in range(len(tok) - 2):
                features.append(tok[i : i + 3])

    for feat in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [round(v / norm, 6) for v in vec]
    return vec


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


class OfflineDeterministicProvider(BaseAIProvider):
    """Zero-cost deterministic fallback provider when no external API key is configured
    or when an external provider hits rate limits / network outage.
    """

    name = "offline"

    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 1600,
    ) -> AIResponse:
        text = self._synthesize(prompt, system_prompt)
        in_tok = max(1, len((system_prompt + " " + prompt).split()))
        out_tok = max(1, len(text.split()))
        return AIResponse(
            text=text,
            provider="offline",
            model="zeno-deterministic-v1",
            input_tokens=in_tok,
            output_tokens=out_tok,
            estimated_cost_usd=0.0,
            used_fallback=True,
        )

    async def embed(self, text: str) -> List[float]:
        return deterministic_embed(text)

    def _synthesize(self, prompt: str, system_prompt: str) -> str:
        lower = prompt.lower()

        # If prompt contains explicit evidence/context sections, summarize relevant lines
        if "context:" in lower or "evidence:" in lower or "transcript:" in lower:
            lines = [ln.strip() for ln in prompt.splitlines() if ln.strip()]
            evidence_lines = [
                ln for ln in lines
                if not ln.lower().startswith(("question:", "user question:", "system:", "instruction:"))
                and len(ln) > 25
            ]
            top_lines = evidence_lines[:6]
            if "tamil" in lower or "தமிழ்" in prompt:
                joined = " ".join(top_lines[:3])
                return (
                    f"[Offline Bilingual Summary / தமிழ் சுருக்கம்]\n"
                    f"கொடுக்கப்பட்ட ஆவணம்/உரையாடலில் இருந்து முக்கிய தகவல்கள்:\n"
                    f"- {joined[:500]}\n\n"
                    f"(குறிப்பு: வெளிப்புற AI API key இல்லாததால் offline extractive முறையில் பதில் உருவாக்கப்பட்டுள்ளது.)"
                )
            bullet_block = "\n".join(f"- {ln[:260]}" for ln in top_lines)
            return (
                "Based on the available evidence (Offline Fallback Mode):\n\n"
                f"{bullet_block}\n\n"
                "Note: Configure `GEMINI_API_KEY` or `GROQ_API_KEY` in `backend/.env` for full generative reasoning."
            )

        if "tamil" in lower or "தமிழ்" in prompt or any("\u0b80" <= ch <= "\u0bff" for ch in prompt):
            return (
                "வணக்கம்! நான் ZENO AI. தற்போது offline fallback முறையில் இயங்குகிறேன்.\n"
                "உங்கள் கோரிக்கை பெறப்பட்டது: \"" + prompt[:180] + "\"\n"
                "ஆவண ஆய்வு, Listen & Explain, பணிகள் (Tasks) மற்றும் நிதி கணக்கீடுகள் முழுமையாக API key இல்லாமலேயே இயங்கும்."
            )

        return (
            "Hello! I am **ZENO AI** (running in Offline Fallback Mode — no external LLM API key configured).\n\n"
            f"I received your request: *\"{prompt[:220]}\"*\n\n"
            "All core platform capabilities—including document parsing & RAG search, Listen & Explain transcription/study-note generation, "
            "deterministic financial calculations, task/project workflows, and DOCX/PDF/PPTX exports—work locally right now. "
            "Add a free-tier `GEMINI_API_KEY` or `GROQ_API_KEY` in `backend/.env` anytime to enable full generative LLM synthesis."
        )
