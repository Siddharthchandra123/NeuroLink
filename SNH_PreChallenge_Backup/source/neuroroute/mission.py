"""Compose the existing planner, scoring functions and executor for the local console."""
from time import perf_counter
from fastapi import APIRouter
from .adaptive_router import route_adaptively
from .assessment import ensure_request_id
from .contracts import RouteRequest
from .executor import DAGExecutor
from .planner import build_plan
from .provider_intelligence import rank_models, generate_with_fallback
from .telemetry import telemetry

router = APIRouter(prefix="/mission", tags=["Mission Console"])

def describe(request):
    request = request.model_copy(update={"request_id": ensure_request_id(request)})
    plan = build_plan(request)
    decision = route_adaptively(request)
    options = dict(modality=plan.assessment.primary_modality.value,
                   complexity=plan.assessment.complexity.value,
                   cost_preference=request.cost_preference, latency_preference=request.latency_preference)
    candidates = [dict(model_id=m.model_id, provider=m.provider, model=m.model_name, score=s)
                  for m, s in rank_models(**options)]
    return request, options, dict(plan=plan, recommendation=decision, candidates=candidates)

@router.post("/preview")
async def preview(request: RouteRequest):
    return describe(request)[2]

@router.post("/execute")
async def execute(request: RouteRequest):
    start = perf_counter()
    request, options, report = describe(request)
    attempts = []
    generated = None
    async def infer(req, context):
        nonlocal generated
        generated = await generate_with_fallback(req.prompt, **options, timeout=600, attempts=attempts)
        return {"provider": generated.provider, "model": generated.model}
    if report["recommendation"].requires_human_approval:
        execution, status = None, "approval_required"
    else:
        execution = await DAGExecutor({"reasoner": infer}).execute(request, report["plan"])
        status = execution.status
    duration = (perf_counter() - start) * 1000
    telemetry.record("mission_execution", request.request_id, {"status": status, "duration_ms": duration})
    return {**report, "status": status, "execution": execution, "attempts": attempts,
            "generation": vars(generated) if generated else None, "duration_ms": duration}
