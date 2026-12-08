"""Provider readiness, ranking, fallback execution and process-local telemetry."""
import os
import time
from dataclasses import dataclass
from .provider_models import ModelRegistry, ModelSpec, model_registry
from .providers import adapter_for, ProviderError


@dataclass
class ProviderEvent:
    model_id: str
    provider: str
    status: str
    latency_ms: float | None
    error: str | None = None


_events: list[ProviderEvent] = []


def _configured(model: ModelSpec) -> bool:
    if not model.enabled:
        return False
    if model.api_key_env and not os.getenv(model.api_key_env):
        return False
    if model.base_url_env and model.provider in {"ollama", "muse"} and not os.getenv(model.base_url_env):
        return False
    return True


def rank_models(*, modality="text", complexity="medium", cost_preference="balanced",
                latency_preference="balanced", registry: ModelRegistry = model_registry):
    complexity_rank = {"low":1, "medium":2, "high":3, "very_high":4}
    required = complexity_rank.get(complexity, 2)
    cost_target = 1 if cost_preference == "low" else 3 if cost_preference == "quality" else 2
    latency_target = 1 if latency_preference == "fast" else 3 if latency_preference == "quality" else 2
    ranked = []
    for model in registry.candidates(modality):
        if not _configured(model) or complexity_rank.get(model.max_complexity, 0) < required:
            continue
        score = 100
        score -= abs(model.cost_tier-cost_target)*12
        score -= abs(model.latency_tier-latency_target)*10
        ranked.append((model, max(0, score)))
    ranked.sort(key=lambda item: (-item[1], item[0].model_id))
    return ranked


def provider_status(registry: ModelRegistry = model_registry):
    result = []
    for model in registry.list_all():
        spec = registry.get(model["model_id"])
        result.append({"model_id":spec.model_id, "provider":spec.provider,
                       "configured":_configured(spec), "enabled":spec.enabled,
                       "note":"Configuration check only; no network health probe performed."})
    return result


async def generate_with_fallback(prompt: str, *, modality="text", complexity="medium",
        cost_preference="balanced", latency_preference="balanced",
        registry: ModelRegistry = model_registry, timeout: float = 30.0, attempts=None):
    ranked = rank_models(modality=modality, complexity=complexity,
        cost_preference=cost_preference, latency_preference=latency_preference, registry=registry)
    if not ranked:
        raise ProviderError("No enabled, configured model satisfies this request.")
    errors = []
    for spec, score in ranked:
        api_key = os.getenv(spec.api_key_env) if spec.api_key_env else None
        base_url = os.getenv(spec.base_url_env) if spec.base_url_env else None
        started = time.perf_counter()
        try:
            result = await adapter_for(spec.provider).generate(model=spec.model_name,
                prompt=prompt, api_key=api_key, base_url=base_url, timeout=timeout)
            _events.append(ProviderEvent(spec.model_id, spec.provider, "success", result.latency_ms))
            if attempts is not None:
                attempts.append({"model_id": spec.model_id, "provider": spec.provider, "status": "success", "latency_ms": result.latency_ms})
            result.__dict__["selection_score"] = score
            result.__dict__["fallback_count"] = len(errors)
            return result
        except ProviderError as exc:
            elapsed = (time.perf_counter()-started)*1000
            _events.append(ProviderEvent(spec.model_id, spec.provider, "failure", elapsed, str(exc)))
            if attempts is not None:
                attempts.append({"model_id": spec.model_id, "provider": spec.provider, "status": "failure", "latency_ms": elapsed})
            errors.append(f"{spec.provider}: {exc}")
    raise ProviderError("All configured providers failed. " + " | ".join(errors))


def recent_provider_events(limit: int = 100):
    return [e.__dict__ for e in _events[-max(1,min(limit,500)):]]
