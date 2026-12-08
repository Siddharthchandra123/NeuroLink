"""Deterministic, explainable request intelligence; scores are heuristics, not probabilities."""
from pydantic import BaseModel, Field
from .assessment import assess_request
from .contracts import RouteRequest

class IntelligenceReport(BaseModel):
    intent: str
    complexity_score: int = Field(ge=0, le=100)
    risk_score: int = Field(ge=0, le=100)
    quality_priority: int = Field(ge=0, le=100)
    latency_priority: int = Field(ge=0, le=100)
    cost_priority: int = Field(ge=0, le=100)
    signals: list[str]
    warnings: list[str]


def analyze_request(request: RouteRequest) -> IntelligenceReport:
    text = request.prompt.lower()
    assessment = assess_request(request)
    if any(x in text for x in ("debug", "fix", "error", "traceback")): intent = "debugging"
    elif any(x in text for x in ("implement", "build", "create", "develop")): intent = "implementation"
    elif any(x in text for x in ("compare", "evaluate", "benchmark")): intent = "evaluation"
    elif any(x in text for x in ("summarize", "summary", "explain")): intent = "explanation"
    elif any(x in text for x in ("search", "latest", "research", "sources")): intent = "research"
    else: intent = "general"

    risk_score = {"low": 10, "medium": 50, "high": 85}[assessment.risk.value]
    if any(x in text for x in ("production", "credentials", "secret", "permission", "delete")):
        risk_score = min(100, risk_score + 10)
    latency = 85 if request.latency_preference == "fast" else 20 if request.latency_preference == "quality" else 50
    cost = 85 if request.cost_preference == "low" else 20 if request.cost_preference == "quality" else 50
    quality = 90 if request.latency_preference == "quality" or request.cost_preference == "quality" else 60
    signals = [f"Detected intent: {intent}.", f"Primary modality: {assessment.primary_modality.value}.", f"Complexity score: {assessment.complexity_score}/100."]
    warnings = []
    if assessment.risk.value == "high": warnings.append("High-impact request: require explicit approval before consequential actions.")
    if request.attachments: signals.append(f"Analyzing {len(request.attachments)} attachment(s).")
    return IntelligenceReport(intent=intent, complexity_score=assessment.complexity_score,
        risk_score=risk_score, quality_priority=quality, latency_priority=latency,
        cost_priority=cost, signals=signals, warnings=warnings)
