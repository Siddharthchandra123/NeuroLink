from neuroroute.adaptive_router import route_adaptively
from neuroroute.capabilities import CapabilityRegistry, ProviderCapability
from neuroroute.contracts import RouteRequest
from neuroroute.intelligence import analyze_request


def test_intent_and_risk_detection():
    report = analyze_request(RouteRequest(prompt="Implement a feature and delete the production database"))
    assert report.intent == "implementation"
    assert report.risk_score >= 50
    assert report.warnings


def test_adaptive_router_returns_recommendation_without_execution():
    decision = route_adaptively(RouteRequest(prompt="Explain this Python function"))
    assert decision.selected_provider
    assert decision.execution_enabled is False
    assert 0 <= decision.score <= 100


def test_high_risk_requires_approval():
    decision = route_adaptively(RouteRequest(prompt="Delete production database"))
    assert decision.requires_human_approval is True
    assert decision.execution_enabled is False
