from fastapi import APIRouter
from .contracts import RouteRequest
from .assessment import assess_request
from .intelligence import analyze_request
from .adaptive_router import route_adaptively
from .capabilities import registry

router = APIRouter(prefix="/v2", tags=["Phase 2 — Intelligent Routing"])

@router.post("/assess")
async def assess(request: RouteRequest):
    return {"assessment": assess_request(request), "intelligence": analyze_request(request)}

@router.post("/adaptive-plan")
async def adaptive_plan(request: RouteRequest):
    return route_adaptively(request)

@router.get("/capabilities")
async def capabilities():
    return {"providers": registry.list_all(), "note": "Registry entries are capability declarations; no provider connectivity is implied."}
