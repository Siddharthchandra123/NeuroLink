# NeuroRoute Phase 3 patch

## Scope
Adds a configurable model registry, provider-neutral ranking, real HTTP adapters
for OpenAI-compatible APIs (OpenAI, Ollama, configured MUSE endpoint), Anthropic,
and Gemini, sequential fallback, provider telemetry, and `/v3` endpoints.

This patch does not claim providers are reachable. Entries are disabled by default.
`GET /v3/providers/status` reports configuration only, not a live network health check.
`POST /v3/generate` makes a real external request and can incur provider charges.

## Apply
Extract the ZIP into `E:\NeuroRoute\neuroroute`, preserving folder structure.
Review the included files before overwriting `neuroroute/api.py` (the patch does not
replace it; only add the router import/include shown below).

Install dependency:
```powershell
python -m pip install "httpx>=0.27,<1"
```

Add to the bottom of `neuroroute/api.py`:
```python
from .phase3_api import router as phase3_router
app.include_router(phase3_router)
```

Run tests from the NeuroRoute project root:
```powershell
python -m pytest .\tests -q
```

## Configure providers
Copy `.env.example` to `.env` for reference, then set the variables in your shell
or load them using your preferred secret manager. The application does not load
`.env` automatically; install/use python-dotenv separately if desired, or set
environment variables directly in PowerShell.

Example for local Ollama:
```powershell
$env:NEUROROUTE_OLLAMA_ENABLED = "true"
$env:OLLAMA_BASE_URL = "http://127.0.0.1:11434/v1"
$env:OLLAMA_MODEL = "qwen2.5:7b"
```

Start:
```powershell
uvicorn neuroroute.api:app --host 127.0.0.1 --port 8010 --reload
```

Endpoints:
- `GET /v3/models`
- `GET /v3/providers/status`
- `POST /v3/rank`
- `POST /v3/generate` (real provider invocation)
- `GET /v3/telemetry/recent`

## Important
- All providers are disabled by default.
- MUSE adapter assumes an OpenAI-compatible endpoint; confirm the actual MUSE API
  contract before enabling it.
- Ollama must expose its OpenAI-compatible endpoint.
- Fallback is sequential and only attempted across enabled/configured candidates.
- No streaming, tool calling, image/audio payload handling, persistent telemetry,
  calibrated cost estimates, or true live health probes are implemented in this phase.
- The ranking score is heuristic, not a probability.
