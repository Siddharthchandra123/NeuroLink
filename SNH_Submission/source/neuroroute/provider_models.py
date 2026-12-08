"""Configurable model registry for Phase 3.

Registry entries describe configured endpoints; they do not imply that a provider
is reachable. Secrets are read from environment variables at request time.
"""
from dataclasses import asdict, dataclass
from typing import Iterable
import os


@dataclass(frozen=True)
class ModelSpec:
    model_id: str
    provider: str
    model_name: str
    modalities: tuple[str, ...] = ("text",)
    max_complexity: str = "high"
    supports_tools: bool = False
    supports_json: bool = False
    cost_tier: int = 2
    latency_tier: int = 2
    base_url_env: str | None = None
    api_key_env: str | None = None
    enabled: bool = True
    tasks: tuple[str, ...] = ()
    context_limit: int | None = None
    verifier: bool = False
    price: float | None = None


class ModelRegistry:
    def __init__(self, models: Iterable[ModelSpec] | None = None):
        self._models = {m.model_id: m for m in (models or [])}

    def register(self, model: ModelSpec) -> None:
        self._models[model.model_id] = model

    def get(self, model_id: str) -> ModelSpec | None:
        return self._models.get(model_id)

    def list_all(self) -> list[dict]:
        return [asdict(m) for m in self._models.values()]

    def candidates(self, modality: str = "text") -> list[ModelSpec]:
        return [m for m in self._models.values()
                if m.enabled and modality in m.modalities]


def _env_model(provider: str, model_id: str, model_name: str, *,
               modalities=("text",), complexity="high", tools=False,
               cost=2, latency=2, base_env=None, key_env=None):
    enabled = os.getenv(f"NEUROROUTE_{provider.upper()}_ENABLED", "false").lower() in {"1", "true", "yes"}
    return ModelSpec(model_id, provider, os.getenv(f"NEUROROUTE_{provider.upper()}_MODEL", model_name),
                     tuple(modalities), complexity, tools, True, cost, latency,
                     base_env, key_env, enabled)


def build_default_registry() -> ModelRegistry:
    return ModelRegistry([
        _env_model("openai", "openai_default", "gpt-4.1-mini", complexity="very_high",
                   tools=True, cost=2, latency=2, base_env="OPENAI_BASE_URL", key_env="OPENAI_API_KEY"),
        _env_model("gemini", "gemini_default", "gemini-2.5-flash", complexity="very_high",
                   tools=True, cost=2, latency=1, base_env="GEMINI_BASE_URL", key_env="GEMINI_API_KEY"),
        _env_model("anthropic", "anthropic_default", "claude-sonnet-4-5", complexity="very_high",
                   tools=True, cost=3, latency=2, base_env="ANTHROPIC_BASE_URL", key_env="ANTHROPIC_API_KEY"),
        _env_model("ollama", "ollama_default", "qwen2.5:7b", complexity="high",
                   cost=1, latency=3, base_env="OLLAMA_BASE_URL", key_env=None),
        _env_model("muse", "muse_default", "muse-default", complexity="very_high",
                   tools=True, cost=2, latency=2, base_env="MUSE_BASE_URL", key_env="MUSE_API_KEY"),
    ])


model_registry = build_default_registry()
