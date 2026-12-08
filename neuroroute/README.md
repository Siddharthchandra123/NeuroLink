# NeuroRoute Core — Phase 1 starter

Independent, explainable routing core. This starter does not modify MUSE Nova or AMD AI Factory and does not call external providers.

## Included
- Typed request, assessment, plan and execution contracts
- Heuristic modality and complexity assessment
- Deterministic rule-based planner
- Dependency-aware asynchronous DAG executor
- In-memory telemetry
- FastAPI planning endpoints and unit tests

The planner is a transparent baseline, not a trained model. Its confidence estimate is not calibrated probability.

## Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest -q
uvicorn neuroroute.api:app --host 127.0.0.1 --port 8010 --reload
```

Open http://127.0.0.1:8010/docs.

## Boundaries
- Keep the service bound to 127.0.0.1 during development.
- No provider keys or credentials are required.
- No shell, browser, email or consequential tools are executed.
- The executor runs only explicitly registered Python handlers.
- Telemetry is volatile and single-process.
- External MUSE and Mission Control adapters are not connected yet.
