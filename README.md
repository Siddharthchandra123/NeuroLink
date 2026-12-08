# NeuroRoute

### Self-Optimizing AI Inference Architecture

**The right model. The right workload. The right compute.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688) ![Ollama](https://img.shields.io/badge/Inference-Ollama-111111) ![SNH](https://img.shields.io/badge/SNH-2026-E04F16)

NeuroRoute is an adaptive AI inference and orchestration platform that replaces fixed model selection with request-aware execution planning. It evaluates task complexity, risk and capability requirements to select computational resources and coordinate inference through a directed acyclic graph (DAG).

Developed for the **SNH 2026 AI Track — Self-Optimizing AI Inference Architecture** challenge.

## The problem

Conventional AI applications often send every request to the same model. Simple requests can consume unnecessary compute, while difficult requests may need retrieval, specialized models, tools or independent verification.

NeuroRoute introduces a provider-independent orchestration layer designed to adapt computation to the workload rather than force every workload through the same pipeline.

## Architecture

### Core inference pipeline

```mermaid
flowchart LR
    A[User Request] --> B[Complexity and Risk Assessment]
    B --> C[Capability-aware Router]
    C --> D[DAG Planner]
    D --> E[Execution Engine]
    E --> F[Configured Model Provider]
    F --> G[Response]
    E --> H[Execution Telemetry]
    F -. Provider failure .-> I[Fallback Candidate]
    I --> G
```

### Target self-optimizing pathway

The following diagram describes the challenge-aligned target architecture, including extensions whose latest implementation status still requires validation.

```mermaid
flowchart TD
    A[Input] --> B[Complexity Estimator]
    B --> C[Budget Allocation and Graph Generation]
    C --> D[Model / Retrieval / Tool / Multimodal Execution]
    D --> E[Confidence and Verification]
    E --> F{Acceptance and Budget Check}
    F -->|Accepted or budget exhausted| G[Final Response and Termination Reason]
    F -->|Insufficient confidence and budget remains| H[Escalation]
    H --> C
    D --> I[Cost and Latency Telemetry]
```

Each execution round is intended to remain acyclic; the outer orchestration loop can generate a new graph when escalation is necessary.

## Capabilities

| Capability | Status |
|---|---|
| Heuristic complexity and risk assessment | Implemented in core |
| Capability registry and adaptive ranking | Implemented in core |
| Deterministic DAG planning and execution | Implemented in core |
| OpenAI-compatible, Gemini and Anthropic adapters | Implemented; live cloud access depends on configuration |
| Local Ollama inference with Qwen 2.5 7B | Demonstrated in initial prototype |
| Sequential provider fallback | Demonstrated in initial prototype |
| Routing explanations and telemetry | Implemented in core |
| Mission Console | Demonstrated in initial prototype |
| Dynamic retrieval and external tools | Latest extension requires validation |
| Confidence-based escalation and verification | Latest extension requires validation |
| Computational budget and termination policies | Latest extension requires validation |
| Multimodal execution | Not verified |
| Measurable improvement over a fixed pipeline | Comparative benchmark required |

Provider failure fallback is distinct from confidence-based escalation. Heuristic ranking scores should not be interpreted as calibrated probabilities.

## Technology stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| API | FastAPI, Pydantic, Uvicorn |
| Provider communication | HTTPX |
| Local inference | Ollama, Qwen 2.5 7B |
| Orchestration | Capability registry, deterministic DAG planner |
| Testing | pytest, pytest-asyncio |
| Development | Windows 11, PowerShell |

## Getting started

The commands below correspond to the original Phase 1–3 backend layout. Run them from the directory containing `pyproject.toml` and the `neuroroute/` package. If the latest submission has a dedicated startup script, use its documented configuration instead.

### 1. Create the environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m pip install "httpx>=0.27,<1"
```

### 2. Configure local inference

Install [Ollama](https://ollama.com/) and ensure its service is running.

```powershell
ollama pull qwen2.5:7b
ollama list
$env:NEUROROUTE_OLLAMA_ENABLED = "true"
$env:OLLAMA_BASE_URL = "http://127.0.0.1:11434/v1"
$env:OLLAMA_MODEL = "qwen2.5:7b"
```

Providers are disabled by default in the original Phase 3 configuration. Set environment variables explicitly; the original application does not automatically load `.env`. Never commit provider credentials.

### 3. Start the backend

```powershell
python -m uvicorn neuroroute.api:app --host 127.0.0.1 --port 8010
```

Open [Swagger UI](http://127.0.0.1:8010/docs) to inspect the available API contracts. The Phase 3 router must be registered in the application for `/v3` routes to appear.

### 4. Run inference

In another PowerShell terminal:

```powershell
$body = @{
    prompt = "Explain artificial intelligence in three sentences."
    modality = "text"
    complexity = "low"
    timeout_seconds = 120
} | ConvertTo-Json

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8010/v3/generate" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

This endpoint performs real inference using configured providers. Cloud providers may incur charges. The original endpoint accepts a caller-supplied complexity category; this example alone does not demonstrate automatic complexity classification.

### 5. Run tests

```powershell
python -m pytest tests -q
```

## API reference

Original Phase 3 endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/v3/models` | Model registry |
| GET | `/v3/providers/status` | Provider configuration status |
| POST | `/v3/rank` | Heuristic candidate ranking |
| POST | `/v3/generate` | Real inference with provider fallback |
| GET | `/v3/telemetry/recent` | Recent provider events |

Configuration status does not establish live provider availability. Consult Swagger for additional endpoints in the current release.

## Performance evaluation

The initial prototype demonstrates local inference, token usage and latency. A rigorous comparison should evaluate a fixed Qwen 2.5 7B pipeline against adaptive execution using identical workloads and comparable quality criteria.

Record end-to-end latency, input/output tokens, model calls, tool calls, task success, verification results and escalation events. Separate cold and warm runs, retain failures, and report sample counts. Monetary savings require valid pricing or measured local operating costs; token reduction alone is not monetary savings.

No unverified percentage improvements are claimed here.

### Development hardware

- AMD Ryzen 7 7735HS
- 64 GB system RAM
- CPU-based local development; no dedicated GPU reported
- Local model demonstrated: Qwen 2.5 7B through Ollama

## Challenge alignment

NeuroRoute addresses the SNH challenge through adaptive model selection, graph-based execution, provider independence and observable inference. The next validation milestone is to demonstrate distinct executable pathways, confidence-driven escalation, bounded termination and measurable improvements against a fixed baseline.

## Roadmap

- Validate dynamic retrieval, tool execution and verification extensions.
- Validate confidence-driven escalation and computational budgets.
- Establish reproducible fixed-versus-adaptive benchmarks.
- Extend vision and audio routing.
- Integrate MUSE Nova and AMD AI Factory capabilities where appropriate.
- Explore hardware-aware inference optimization.

## Demonstration and submission

<!-- Add the public demo video and presentation links here before publishing. -->

The Mission Console is designed to expose routing decisions, generated responses and execution telemetry. The initial SNH demonstration is 4 minutes 40 seconds long.

## Author

**Siddharth Chandra**  
B.Tech — Computer Science and Engineering (AI & ML)  
ABES Engineering College  
[GitHub](https://github.com/Siddharthchandra123/)

## License

Refer to the repository's license, if provided. Public repository visibility alone does not grant permission to reuse or redistribute the code.
