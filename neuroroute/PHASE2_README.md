# NeuroRoute Phase 2 — Intelligent Routing Engine

This phase adds deterministic request-intent analysis, explainable heuristic priorities, an in-memory provider capability registry, and capability-aware provider recommendations.

## Safety and scope
- This is a recommendation engine only. `execution_enabled` is always false.
- No MUSE, AMD, cloud, model, or external provider is contacted.
- High-risk requests are flagged for human approval; this does not itself implement an approval workflow.
- Scores are transparent heuristics, not calibrated probabilities or measured performance.
- Phase 1 endpoints and modules remain in place.

## New endpoints
- `POST /v2/assess`
- `POST /v2/adaptive-plan`
- `GET /v2/capabilities`

Run tests with `python -m pytest -q`.
