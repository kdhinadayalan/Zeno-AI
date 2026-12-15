from typing import List

import httpx

from app.services.ai.base import AIResponse, BaseAIProvider
from app.services.ai.offline_provider import deterministic_embed


class OpenAICompatibleProvider(BaseAIProvider):
    """Supports Groq free-tier API or any OpenAI-compatible chat completions endpoint."""

    def __init__(self, name: str, base_url: str, api_key: str, model: str):
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 1600,
    ) -> AIResponse:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        async with httpx.AsyncClient(timeout=35.0) as client:
            resp = await client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        choices = data.get("choices") or []
        text = ((choices[0].get("message") or {}).get("content", "") if choices else "").strip()
        usage = data.get("usage") or {}
        return AIResponse(
            text=text or "No content returned by model provider.",
            provider=self.name,
            model=self.model,
            input_tokens=int(usage.get("prompt_tokens", 0)),
            output_tokens=int(usage.get("completion_tokens", 0)),
            estimated_cost_usd=0.0,
            used_fallback=False,
            raw=data,
        )

    async def embed(self, text: str) -> List[float]:
        # Groq does not expose a free general embedding endpoint; deterministic local vector works reliably.
        return deterministic_embed(text)
