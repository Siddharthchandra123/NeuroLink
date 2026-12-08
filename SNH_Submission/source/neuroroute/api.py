from fastapi import FastAPI
from .contracts import RouteRequest
from .planner import build_plan
from .telemetry import telemetry

app = FastAPI(title="NeuroRoute Core", version="0.1.0",
    description="Explainable adaptive routing planner — local development baseline.")

@app.get("/health")
async def health():
    return {"status":"ok","service":"neuroroute-core","version":"0.1.0"}

@app.post("/v1/plan")
async def plan_route(request: RouteRequest):
    plan = build_plan(request)
    telemetry.record("plan_created", plan.request_id, {
        "node_count":len(plan.nodes), "complexity":plan.assessment.complexity.value,
        "risk":plan.assessment.risk.value})
    return plan

@app.post("/v1/route")
async def route_request(request: RouteRequest):
    plan = build_plan(request)
    telemetry.record("route_planned", plan.request_id, {
        "nodes":[n.component.value for n in plan.nodes],
        "complexity_score":plan.assessment.complexity_score})
    return {"status":"planned","execution_enabled":False,
        "message":"Phase 1 planning-only mode; no provider or external tool was invoked.","plan":plan}

@app.get("/v1/telemetry/recent")
async def recent_telemetry(limit:int=100):
    return {"events":telemetry.recent(max(1,min(limit,500)))}

# Phase 2 routes are additive; all Phase 1 endpoints remain available.
from .phase3_api import router as phase3_router
from .phase2_api import router as phase2_router
from .mission import router as mission_router
app.include_router(phase2_router)
app.include_router(phase3_router)
app.include_router(mission_router)
from .pathway import router as pathway_router
app.include_router(pathway_router)
