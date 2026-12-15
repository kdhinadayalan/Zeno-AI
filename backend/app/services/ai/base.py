from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class AIResponse:
    text: str
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0
    used_fallback: bool = False
    raw: Optional[Dict[str, Any]] = field(default=None, repr=False)


class BaseAIProvider:
    name: str = "base"

    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 1600,
    ) -> AIResponse:
        raise NotImplementedError

    async def embed(self, text: str) -> List[float]:
        raise NotImplementedError
