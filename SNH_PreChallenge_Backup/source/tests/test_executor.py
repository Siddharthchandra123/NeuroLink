import pytest
from neuroroute.contracts import Assessment, Complexity, Component, Modality, PlanNode, RiskLevel, RoutePlan, RouteRequest
from neuroroute.executor import DAGExecutor, DAGValidationError, topological_order

def test_topological_sort_and_cycle_detection():
    nodes=[PlanNode(id="b",component=Component.REASONER,depends_on=["a"]),PlanNode(id="a",component=Component.INPUT_NORMALIZER)]
    assert [n.id for n in topological_order(nodes)] == ["a","b"]
    with pytest.raises(DAGValidationError):
        topological_order([PlanNode(id="a",component=Component.REASONER,depends_on=["b"]),PlanNode(id="b",component=Component.REASONER,depends_on=["a"])])

@pytest.mark.asyncio
async def test_executor_calls_handlers_in_dependency_order():
    calls=[]
    async def handler(req, ctx):
        calls.append(ctx["node"]["id"])
        return {"ok":True}
    assessment=Assessment(modalities=[Modality.TEXT],primary_modality=Modality.TEXT,complexity_score=10,
        complexity=Complexity.LOW,risk=RiskLevel.LOW,requires_retrieval=False,requires_tools=False,
        requires_verification=False,rationale=[])
    plan=RoutePlan(request_id="t1",assessment=assessment,nodes=[
        PlanNode(id="first",component=Component.INPUT_NORMALIZER),
        PlanNode(id="second",component=Component.REASONER,depends_on=["first"])],
        estimated_cost_class="low",estimated_latency_class="low",confidence_estimate=.65,explanation=[])
    executor=DAGExecutor()
    executor.register("input_normalizer",handler)
    executor.register("reasoner",handler)
    result=await executor.execute(RouteRequest(prompt="hi"),plan)
    assert calls == ["first","second"] and result.status == "completed"
