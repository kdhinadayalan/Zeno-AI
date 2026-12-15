from typing import List

import httpx

from app.core.config import get_settings
from app.services.ai.base import AIResponse, BaseAIProvider
from app.services.ai.offline_provider import deterministic_embed


class GeminiProvider(BaseAIProvider):
    name = "gemini"

    def __init__(self, api_key: str, model: str, embedding_model: str):
        self.api_key = api_key
        self.model = model
        self.embedding_model = embedding_model
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"

    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 1600,
    ) -> AIResponse:
        url = f"{self.base_url}/models/{self.model}:generateContent"
        payload: dict = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        async with httpx.AsyncClient(timeout=35.0) as client:
            resp = await client.post(url, params={"key": self.api_key}, json=payload)
            resp.raise_for_status()
            data = resp.json()

        candidates = data.get("candidates") or []
        parts = (((candidates[0] if candidates else {}).get("content") or {}).get("parts")) or []
        text = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()
        usage = data.get("usageMetadata") or {}
        return AIResponse(
            text=text or "No response content returned by Gemini.",
            provider="gemini",
            model=self.model,
            input_tokens=int(usage.get("promptTokenCount", 0)),
            output_tokens=int(usage.get("candidatesTokenCount", 0)),
            estimated_cost_usd=0.0,
            used_fallback=False,
            raw=data,
        )

    async def embed(self, text: str) -> List[float]:
        settings = get_settings()
        if not self.api_key:
            return deterministic_embed(text)
        url = f"{self.base_url}/models/{self.embedding_model}:embedContent"
        payload = {
            "model": f"models/{self.embedding_model}",
            "content": {"parts": [{"text": text[:8000]}]},
        }
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(url, params={"key": self.api_key}, json=payload)
                resp.raise_for_status()
                values = (resp.json().get("embedding") or {}).get("values")
                if isinstance(values, list) and values:
                    return values
        except Exception:
            if settings.AI_FALLBACK_TO_OFFLINE:
                return deterministic_embed(text)
            raise
        return deterministic_embed(text)
