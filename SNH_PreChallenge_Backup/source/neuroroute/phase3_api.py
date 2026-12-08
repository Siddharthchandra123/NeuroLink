from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from .provider_models import model_registry
from .provider_intelligence import provider_status, rank_models, generate_with_fallback, recent_provider_events
from .providers import ProviderError

router = APIRouter(prefix="/v3", tags=["Phase 3 — Model & Provider Intelligence"])


class ModelRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=100_000)
    modality: str = "text"
    complexity: str = "medium"
    cost_preference: str = "balanced"
    latency_preference: str = "balanced"
    timeout_seconds: float = Field(default=30.0, gt=0, le=120)


@router.get("/models")
async def models():
    return {"models":model_registry.list_all()}


@router.get("/providers/status")
async def providers():
    return {"providers":provider_status()}


@router.post("/rank")
async def rank(request: ModelRequest):
    ranked = rank_models(modality=request.modality, complexity=request.complexity,
        cost_preference=request.cost_preference, latency_preference=request.latency_preference)
    return {"candidates":[{"model_id":m.model_id,"provider":m.provider,"model":m.model_name,
                            "score":score} for m,score in ranked],
            "note":"Ranking is heuristic. Configuration checks do not prove live provider availability."}


@router.post("/generate")
async def generate(request: ModelRequest):
    try:
        result = await generate_with_fallback(request.prompt, modality=request.modality,
            complexity=request.complexity, cost_preference=request.cost_preference,
            latency_preference=request.latency_preference, timeout=request.timeout_seconds)
        return {"status":"completed", **result.__dict__}
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/telemetry/recent")
async def provider_telemetry(limit: int = 100):
    return {"events":recent_provider_events(limit)}
