from neuroroute.provider_models import ModelRegistry, ModelSpec
from neuroroute.provider_intelligence import rank_models


def test_model_registry_filters_by_modality():
    registry = ModelRegistry([
        ModelSpec("text-a","ollama","qwen",("text",),enabled=True),
        ModelSpec("vision-a","ollama","llava",("image",),enabled=True),
    ])
    assert [m.model_id for m in registry.candidates("image")] == ["vision-a"]


def test_rank_models_requires_enabled_and_configured(monkeypatch):
    monkeypatch.setenv("NEUROROUTE_OPENAI_ENABLED","true")
    monkeypatch.setenv("OPENAI_API_KEY","test-key")
    registry = ModelRegistry([
        ModelSpec("openai-a","openai","test-model",("text",),"very_high",
                  cost_tier=2,latency_tier=2,api_key_env="OPENAI_API_KEY",enabled=True),
        ModelSpec("off","ollama","off-model",("text",),enabled=False),
    ])
    ranked = rank_models(registry=registry, complexity="high")
    assert len(ranked) == 1
    assert ranked[0][0].model_id == "openai-a"


def test_default_registry_does_not_enable_providers_by_default(monkeypatch):
    for key in ("NEUROROUTE_OPENAI_ENABLED","NEUROROUTE_GEMINI_ENABLED",
                "NEUROROUTE_ANTHROPIC_ENABLED","NEUROROUTE_OLLAMA_ENABLED",
                "NEUROROUTE_MUSE_ENABLED"):
        monkeypatch.delenv(key, raising=False)
    from neuroroute.provider_models import build_default_registry
    assert build_default_registry().candidates("text") == []
