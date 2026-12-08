# NeuroRoute architecture

![Local execution path](demo/architecture.svg)

The Mission Console sends JSON over a same-origin proxy on port 8510. The proxy permits the console's five read and execution operations against the loopback FastAPI service on port 8010. All inference in the submission profile uses Ollama on port 11434.

| Layer | Responsibility | Source |
| --- | --- | --- |
| Request and assessment | Validate typed input. Classify modality, complexity, risk and capability requirements using deterministic rules. | `contracts.py`, `assessment.py`, `intelligence.py` |
| Plan | Build a dependency graph. Rank declared capabilities and return a planning recommendation with reasons. | `planner.py`, `adaptive_router.py` |
| Model selection | Filter enabled and configured models by modality and maximum complexity. Rank eligible entries against cost and latency preferences, breaking ties by model ID. Scores are heuristic. | `provider_models.py`, `provider_intelligence.py` |
| Execution | Walk the DAG in dependency order. The console registers the reasoner handler. Other capabilities retain the executor's explicit skipped status. High-risk console requests return an approval-required record before execution. | `executor.py`, `mission.py` |
| Inference and fallback | Call the selected HTTP adapter. A provider error advances to the next eligible candidate. Return the actual response, provider, model, usage if reported, and attempt history. | `providers/http_adapters.py`, `provider_intelligence.py` |
| Evidence | Record request-local attempts and timings. Core and provider telemetry remain in memory for the life of the process. Benchmark files are explicit snapshots. | `mission.py`, `telemetry.py`, `tools/measure.py` |

The browser uses `/mission/preview` to show the plan and `/mission/execute` to request an independent execution. Both use a shared request ID. End-to-end time wraps the execute HTTP round trip, including planning inside that call. The separate preview is excluded. Provider time measures the adapter call. The benchmark client talks directly to port 8010. The browser timer also includes its frontend proxy.

The planning registry contains MUSE and AMD capability declarations. The model registry separately controls executable endpoints. The demo exercises an Ollama OpenAI-compatible adapter with Qwen. Real MUSE Nova and AMD AI Factory integration remain roadmap items. A full approval workflow, live polling of every provider and persistent telemetry are also outside the implemented path.

## Submission changes

The submission copy mounts the existing Phase 2 router, declares the existing HTTP adapter dependency at runtime, and adds the mission endpoints. The fallback loop can append sanitized attempt metadata to a request-local list. Original v1, v2 and v3 contracts remain available. The frontend, benchmark harness and recording assets are separate from the original project.
