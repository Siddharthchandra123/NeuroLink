# NeuroRoute final challenge evidence

The prior package and 4:40 video remain available under `SNH_PreChallenge_Backup`. The revised release runs the established FastAPI contracts and DAG executor with an additive `/v4` orchestration API. The original SNH editorial deck supplies the section order and AI checklist.

| Challenge capability | Baseline | Final | Evidence and limits |
| --- | --- | --- | --- |
| Complexity, risk and capability assessment | PARTIAL | VERIFIED | Hybrid rules score operation count, depth and task category. On 18 new labeled examples, category matched 18/18 and complexity matched 16/18. |
| At least three computational components | VERIFIED | VERIFIED | Three installed text models appear in actual response traces. Calculator, lexical retrieval and vision also execute. |
| Dynamic graph and model selection | PARTIAL | VERIFIED | Different paths activate different DAG nodes. Preview shows ranked eligible models. Execution exposes graph IDs, timestamps and actual models. |
| Confidence estimation | MISSING | VERIFIED | Scores measure the fraction of applicable checks passed. Objective checks cover JSON, requested fields, sentence count, numeric result and source quotation. Open-domain factual confidence remains uncalibrated. |
| Verification | MISSING | VERIFIED | Deterministic checks and a separate model review call. On reasoning tasks, review can use the same model in a distinct call. |
| Automatic escalation and termination | PARTIAL | VERIFIED | Failed quality checks scheduled a second bounded round. Two benchmark cases reached acceptance after revision. One exhausted its revision allowance. Provider error fallback has separate evidence. |
| Computational budget | MISSING | VERIFIED | Caps input and generated tokens, model and tool calls, verification and escalation counts, and elapsed time. A browser request with zero allowed model calls dispatched no inference. A monetary limit rejects unpriced work before execution. |
| Cost and latency tracking | PARTIAL | PARTIAL | Recorded model calls, tokens, client latency and per-node time. Monetary cost, power and FLOPs remain unavailable. |
| Retrieval and tools | MISSING | VERIFIED | Local versioned text collection, lexical passages, citation checks, calculator and restricted unit conversions. MUSE Nova RAG uses its own collection service and database. The submission uses a standalone collection. |
| Multimodal | PARTIAL | VERIFIED | The image path ran cached ViT ImageNet classification on a cat photograph. Cached Whisper transcribed a short English PCM WAV through the live backend. Image scope is classification, and audio scope is English transcription. |
| Measurable improvement | PARTIAL | VERIFIED | 14 paired prompts. Median latency fell 6.9% and rubric coverage rose from 92.9% to 100%. Mean latency rose 10.1%. Both arms completed 13/14 tasks. |
| Existing API compatibility | VERIFIED | VERIFIED | 15 previous tests plus 22 targeted tests passed. Live original health and compatible routes were checked. |
| Mission Console | VERIFIED | VERIFIED | Browser capture checks three models, calculator, grounded answer, escalation, the zero-call budget and recorded provider failure. |

## Judging criteria

| Criterion | Evidence | Remaining limit |
| --- | --- | --- |
| Technical implementation · 25% | Bounded DAG rounds, live model registry, tools, runtime trace and 37 passing automated tests | Optional media requires locally cached weights and dependencies |
| Innovation and originality · 20% | The controller changes the computation graph, applies evidence-based checks and schedules a bounded revision | Policy uses explicit rules and requires calibration on broader workloads |
| Problem solving and impact · 20% | Better median latency and rubric coverage in the paired CPU run | Higher mean latency and token consumption, equal task success |
| User experience · 15% | Real outputs, token and latency reporting, graph decisions, budget and trace in the existing editorial console | Single-host workflow |
| Scalability and feasibility · 10% | Local CPU execution and explicit limits on all active calls | No concurrent throughput, power or cloud cost study |
| Presentation and demonstration · 10% | Original editorial section order and checklist, plus screen-recorded local runs and an updated benchmark exhibit | Offline synthesized narration |

## Benchmark design

Each of seven workload groups has two prompts. Fixed Qwen 2.5 7B and adaptive execution received the same request and 128-token answer cap. Generation uses temperature zero and seed 7. For retrieval questions, the fixed arm receives the same preselected passage text as the adaptive arm. Fixed-arm latency includes passage lookup, but its tool counter counts dispatched graph tools and remains zero. The adaptive budget also includes verification and revision tokens. Fixed and adaptive task success both require full rubric coverage and normal path completion. The adaptive acceptance rule can be stricter than rubric coverage.

The initial run and the retained final raw files document the correction of citation, currency formatting, and answer-constraint checks. Unaffected cases keep their original measurements. Changed cases were measured again. Residency groups use Ollama's reported initial model state. These groups reflect the observed mix and do not represent forced cold starts. P95 is the nearest rank and uses 14 samples per arm.

## API and source changes

`source/neuroroute/pathway.py` orchestrates rounds using `RoutePlan` and `DAGExecutor`. `pathway_policy.py` assesses requests and checks the result. `pathway_tools.py` provides lexical search and validated arithmetic. `perception.py` manages optional local media workers. `source/console/static/pathways.js` adds the graph and evidence panels. `Start-Final.ps1` starts the upgrade on 8011 and 8511 alongside the original. The `tools/` directory contains the benchmark, tests and demo reproduction utilities. Raw evidence, summaries and screenshots are in `evidence/final/`.

`GET /v4/registry` lists recognized installed text models. `POST /v4/preview` returns an assessment, graph nodes and ordered candidates. `POST /v4/execute` returns the best answer, all executed rounds, provider attempts, tool outputs and remaining budget. `GET /v4/benchmark` returns the actual comparison summary. `GET /v4/examples` returns the saved isolated fallback receipt. Interactive request and response schemas are available in Swagger.

The reference collection is stored under `source/neuroroute/knowledge/`. Each text line is a searchable passage with a stable filename and line identifier. Add or edit UTF-8 text documents in that directory to change the collection.

## Executed graph examples

The API exposes node IDs and dependency lists. These paths come from the live Mission Console runs.

| Request | Graph |
| --- | --- |
| Capital of India | Assessment → Qwen 2.5 0.5B → confidence → final response |
| Compound interest | Assessment → calculator → local inference → numeric verification → confidence → final response |
| Runtime guide | Assessment → local search → local inference → quotation and citation verification → confidence → final response |
| Payment architecture | Assessment → Qwen 2.5 7B → separate review pass → confidence → final response |
| Archive flush interval | Initial retrieval graph scored 0.6667. A new graph reused the retrieved passage, called Qwen 2.5 7B, and scored 1.0 on re-verification. |
| Zero model calls | Assessment completed. The reasoner stopped before dispatch. Termination was budget_model_calls. |

The deployment uses a single-process service and an in-memory trace for live requests. Benchmark and demo evidence persist on disk. The backend enforces wall time by cancelling its await and terminating optional media workers. Ollama owns its runner and may take time to stop a cancelled request. Supported hosted adapters remain available through the legacy API. The final local pathway only dispatches installed Ollama models and locally configured perception processes.

## Reproduce

Use the repository Python environment and leave the local Ollama and final services running. The benchmark tool resumes from JSON checkpoints in evidence/final/runs. Use an empty evidence run directory for new observations and retain the submitted measurements in a separate directory.

```powershell
python -m pytest .\source\tests -q
python -B .\tools\evaluate_policy.py
python -B .\tools\final_bench.py
```
