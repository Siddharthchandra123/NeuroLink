"""In-memory capability registry for Phase 2. No external providers are invoked."""
from dataclasses import dataclass, asdict
from typing import Iterable

@dataclass(frozen=True)
class ProviderCapability:
    provider_id: str
    modalities: tuple[str, ...]
    max_complexity: str
    supports_tools: bool = False
    supports_retrieval: bool = False
    supports_verification: bool = False
    cost_tier: int = 2       # 1=low, 2=medium, 3=high
    latency_tier: int = 2    # 1=fast, 2=medium, 3=slow
    available: bool = True

class CapabilityRegistry:
    def __init__(self, providers: Iterable[ProviderCapability] | None = None):
        self._providers = {p.provider_id: p for p in (providers or [])}

    def register(self, provider: ProviderCapability) -> None:
        self._providers[provider.provider_id] = provider

    def list_all(self) -> list[dict]:
        return [asdict(p) for p in self._providers.values()]

    def candidates(self, modality: str) -> list[ProviderCapability]:
        return [p for p in self._providers.values()
                if p.available and modality in p.modalities]

registry = CapabilityRegistry([
    ProviderCapability("muse_text", ("text", "document"), "very_high", True, True, True, 2, 2),
    ProviderCapability("muse_multimodal", ("text", "image", "audio", "video", "document", "mixed"), "high", True, True, True, 2, 2),
    ProviderCapability("local_lightweight", ("text", "document"), "medium", False, False, True, 1, 1),
    ProviderCapability("amd_vllm_worker", ("text",), "very_high", False, False, True, 2, 2),
])
