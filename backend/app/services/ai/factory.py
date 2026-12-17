from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import ApiUsage, UserSettings
from app.services.ai.base import AIResponse, BaseAIProvider
from app.services.ai.gemini_provider import GeminiProvider
from app.services.ai.offline_provider import OfflineDeterministicProvider
from app.services.ai.openai_compat_provider import OpenAICompatibleProvider


def get_ai_provider() -> BaseAIProvider:
    settings = get_settings()
    choice = settings.AI_PROVIDER.lower().strip()

    if choice == "gemini" and settings.GEMINI_API_KEY:
        return GeminiProvider(
            api_key=settings.GEMINI_API_KEY,
            model=settings.GEMINI_MODEL,
            embedding_model=settings.GEMINI_EMBEDDING_MODEL,
        )

    if choice == "groq" and settings.GROQ_API_KEY:
        return OpenAICompatibleProvider(
            name="groq",
            base_url="https://api.groq.com/openai/v1",
            api_key=settings.GROQ_API_KEY,
            model=settings.GROQ_MODEL,
        )

    if choice == "ollama":
        return OpenAICompatibleProvider(
            name="ollama",
            base_url=settings.OLLAMA_BASE_URL,
            api_key="ollama",
            model=settings.OLLAMA_MODEL,
        )

    if choice == "openai_compatible" and settings.OPENAI_COMPAT_BASE_URL:
        return OpenAICompatibleProvider(
            name="openai_compatible",
            base_url=settings.OPENAI_COMPAT_BASE_URL,
            api_key=settings.OPENAI_COMPAT_API_KEY or "local",
            model=settings.OPENAI_COMPAT_MODEL or "gpt-4o-mini",
        )

    return OfflineDeterministicProvider()


async def run_ai_completion(
    prompt: str,
    *,
    system_prompt: str = "",
    temperature: float = 0.3,
    max_tokens: int = 1600,
    db: Optional[Session] = None,
    user_id: Optional[str] = None,
    execution_id: Optional[str] = None,
) -> AIResponse:
    settings = get_settings()
    provider = get_ai_provider()

    # Enforce Business Confidentiality Mode & Monthly Token Budget Guardrails
    if db is not None and user_id is not None:
        user_settings = db.query(UserSettings).filter(UserSettings.user_id == user_id).first()
        if user_settings:
            if user_settings.confidential_mode and provider.name not in ("offline", "ollama"):
                provider = (
                    OpenAICompatibleProvider("ollama", settings.OLLAMA_BASE_URL, "ollama", settings.OLLAMA_MODEL)
                    if settings.OLLAMA_BASE_URL and settings.AI_PROVIDER.lower().strip() == "ollama"
                    else OfflineDeterministicProvider()
                )
            else:
                used_tokens = sum(
                    (u.input_tokens + u.output_tokens)
                    for u in db.query(ApiUsage).filter(ApiUsage.user_id == user_id).all()
                    if "tts" not in u.provider
                )
                if used_tokens >= user_settings.monthly_token_limit:
                    provider = OfflineDeterministicProvider()

    try:
        resp = await provider.generate(
            prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )
    except Exception:
        if settings.AI_FALLBACK_TO_OFFLINE and not isinstance(provider, OfflineDeterministicProvider):
            resp = await OfflineDeterministicProvider().generate(
                prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        else:
            raise

    if db is not None and user_id is not None:
        db.add(
            ApiUsage(
                user_id=user_id,
                execution_id=execution_id,
                provider=resp.provider,
                model=resp.model,
                input_tokens=resp.input_tokens,
                output_tokens=resp.output_tokens,
                estimated_cost_usd=resp.estimated_cost_usd,
            )
        )
        db.flush()
    return resp


async def run_ai_embedding(text: str) -> List[float]:
    settings = get_settings()
    if settings.EMBEDDING_PROVIDER.lower() == "fastembed":
        try:
            vec = _get_fastembed_vec(text, settings.FASTEMBED_MODEL)
            if vec:
                return vec
        except Exception:
            pass
    provider = get_ai_provider()
    try:
        return await provider.embed(text)
    except Exception:
        return await OfflineDeterministicProvider().embed(text)


_fastembed_instance = None


def _get_fastembed_vec(text: str, model_name: str) -> List[float]:
    global _fastembed_instance
    from fastembed import TextEmbedding  # type: ignore

    if _fastembed_instance is None:
        _fastembed_instance = TextEmbedding(model_name=model_name)
    vecs = list(_fastembed_instance.embed([text[:4000]]))
    if vecs:
        return [float(x) for x in vecs[0]]
    return []
