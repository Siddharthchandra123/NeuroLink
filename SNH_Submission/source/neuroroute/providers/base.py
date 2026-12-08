from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class GenerationResult:
    provider: str
    model: str
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_ms: float = 0.0


class ProviderError(RuntimeError):
    pass


class ProviderAdapter(ABC):
    @abstractmethod
    async def generate(self, *, model: str, prompt: str, api_key: str | None,
                       base_url: str | None, timeout: float) -> GenerationResult:
        raise NotImplementedError
