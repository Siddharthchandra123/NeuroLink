"""Capability-aware route selection. Produces a recommendation only; it never executes providers."""
from pydantic import BaseModel, Field
from .assessment import assess_request, ensure_request_id
from .capabilities import registry, ProviderCapability
from .contracts import RouteRequest
from .intelligence import analyze_request

class AdaptiveDecision(BaseModel):
    request_id: str
    intent: str
    selected_provider: str
    alternatives: list[str]
    score: int = Field(ge=0, le=100)
    requires_human_approval: bool
    execution_enabled: bool = False
    rationale: list[str]
    warnings: list[str]

_COMPLEXITY = {"low": 1, "medium": 2, "high": 3, "very_high": 4}
_MAX = {"low": 1, "medium": 2, "high": 3, "very_high": 4}

def _score(p: ProviderCapability, modality: str, complexity: str, tools: bool, retrieval: bool, verify: bool, intelligence) -> int:
    score = 50
    if modality in p.modalities: score += 20
    if _MAX[p.max_complexity] >= _COMPLEXITY[complexity]: score += 15
    else: score -= 30
    if tools and p.supports_tools: score += 8
    if retrieval and p.supports_retrieval: score += 8
    if verify and p.supports_verification: score += 5
    score -= abs(p.cost_tier - (1 if intelligence.cost_priority > 70 else 3 if intelligence.cost_priority < 30 else 2)) * 4
    score -= abs(p.latency_tier - (1 if intelligence.latency_priority > 70 else 3 if intelligence.latency_priority < 30 else 2)) * 4
    return max(0, min(100, score))

def route_adaptively(request: RouteRequest) -> AdaptiveDecision:
    assessment = assess_request(request)
    intelligence = analyze_request(request)
    modality = assessment.primary_modality.value
    candidates = registry.candidates(modality)
    if not candidates:
        candidates = registry.candidates("text")
    ranked = sorted(((p, _score(p, modality, assessment.complexity.value,
        assessment.requires_tools, assessment.requires_retrieval,
        assessment.requires_verification, intelligence)) for p in candidates),
        key=lambda x: (-x[1], x[0].provider_id))
    selected, score = ranked[0] if ranked else (None, 0)
    if selected is None:
        provider_id, alternatives = "manual_review", []
        rationale = ["No registered provider supports this request modality."]
    else:
        provider_id = selected.provider_id
        alternatives = [p.provider_id for p, _ in ranked[1:]]
        rationale = [f"Selected {provider_id} using capability fit and request preferences.",
                     f"Capability match score: {score}/100 (heuristic, not a probability)."]
    approval = assessment.risk.value == "high"
    if approval: rationale.append("Execution must remain blocked pending explicit human approval.")
    return AdaptiveDecision(request_id=ensure_request_id(request), intent=intelligence.intent,
        selected_provider=provider_id, alternatives=alternatives, score=score,
        requires_human_approval=approval, rationale=rationale, warnings=intelligence.warnings)
