from .assessment import assess_request, ensure_request_id
from .contracts import Component, Complexity, Modality, PlanNode, RoutePlan, RouteRequest

def build_plan(request: RouteRequest) -> RoutePlan:
    assessment = assess_request(request)
    nodes = []
    def add(component, deps=None, config=None):
        node_id = f"n{len(nodes)+1}_{component.value}"
        nodes.append(PlanNode(id=node_id, component=component, depends_on=deps or [], config=config or {}))
        return node_id

    previous = []
    modalities = set(assessment.modalities)
    if request.attachments: previous = [add(Component.INPUT_NORMALIZER)]
    if Modality.IMAGE in modalities: previous = [add(Component.VISION, previous)]
    if Modality.AUDIO in modalities: previous = [add(Component.AUDIO, previous)]
    if Modality.DOCUMENT in modalities: previous = [add(Component.DOCUMENT_PARSER, previous)]
    if Modality.VIDEO in modalities: previous = [add(Component.VISION, previous, {"mode":"video_frames_pending"})]
    if assessment.requires_retrieval: previous = [add(Component.RETRIEVAL, previous)]
    previous = [add(Component.REASONER, previous, {
        "complexity": assessment.complexity.value, "risk": assessment.risk.value,
        "latency_preference": request.latency_preference, "cost_preference": request.cost_preference})]
    if assessment.requires_tools:
        previous = [add(Component.TOOL_AGENT, previous, {"approval_required_for_consequential_actions": True})]
    if assessment.requires_verification: previous = [add(Component.VERIFIER, previous)]

    cost = "low" if assessment.complexity == Complexity.LOW else "high" if assessment.complexity in {Complexity.HIGH, Complexity.VERY_HIGH} else "medium"
    latency = "low" if request.latency_preference == "fast" else "high" if assessment.complexity in {Complexity.HIGH, Complexity.VERY_HIGH} else "medium"
    explanation = [
        f"Detected modality: {assessment.primary_modality.value}.",
        f"Complexity baseline: {assessment.complexity.value} ({assessment.complexity_score}/100).",
        f"Risk classification: {assessment.risk.value}.",
        "Deterministic planning only; no external provider was called.",
        *assessment.rationale
    ]
    # Heuristic plan-stability score only; not calibrated probability.
    confidence = 0.65 if assessment.complexity == Complexity.LOW else 0.60
    if len(assessment.modalities) > 1: confidence -= 0.05
    if assessment.risk.value == "high": confidence -= 0.10
    confidence = max(0.35, min(confidence, 0.85))
    return RoutePlan(request_id=ensure_request_id(request), assessment=assessment, nodes=nodes,
        estimated_cost_class=cost, estimated_latency_class=latency,
        confidence_estimate=confidence, explanation=explanation)
