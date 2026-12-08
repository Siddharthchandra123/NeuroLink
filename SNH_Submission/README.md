# NeuroRoute · SNH submission

## Final challenge release

Use the upgraded launcher for multi-model graph execution, conditional retrieval and tools, confidence checks and budgeted revision. It listens on ports 8011 and 8511. The earlier startup and benchmark instructions below reproduce the initial demo.

```powershell
ollama list
.\Start-Final.ps1 -Service Backend
```

In a second PowerShell terminal in this directory:

```powershell
.\Start-Final.ps1 -Service Frontend
```

The supported Ollama models are `qwen2.5:0.5b`, `qwen2.5:7b` and `qwen2.5-coder:3b`. Use ollama pull for any missing tag. The shipped image path uses optional cached ViT weights with Torch, Transformers and Pillow. On the submission host, pass `-MediaPython C:\Users\Lenovo\miniconda3\python.exe` to the backend launcher for optional media. WAV requires NumPy, a cached Whisper model and mono 16 kHz PCM16 audio.

[Final console](http://127.0.0.1:8511/) · [Final Swagger](http://127.0.0.1:8011/docs) · [Compliance and judging evidence](FINAL_COMPLIANCE.md) · [Final benchmark](evidence/final/summary.json) · [Final architecture](demo/final-architecture.svg) · [Final narration](demo/Final-Narration.md) · [Final video](NeuroRoute_SNH_Final_Demo_2026.mp4) · [Final presentation](NeuroRoute_SNH_Final_Editorial.pptx)

NeuroRoute assesses a prompt, builds an execution graph, ranks eligible models, runs a provider, and exposes the decision alongside the answer. The Mission Console and FastAPI backend run locally. The recorded demonstration uses Qwen 2.5 7B through Ollama on Windows.

[Watch the demonstration](NeuroRoute_SNH_Demo_2026.mp4) · [Read the architecture](ARCHITECTURE.md) · [Inspect the benchmark data](evidence/benchmarks.json) · [Read the narration](demo/Narration.md)

## Start the backend

From the submission directory, check the installed Ollama model and start the service. The launcher reuses the existing NeuroRoute virtual environment on the submission machine.

```powershell
ollama list
.\Start-NeuroRoute.ps1 -Service Backend
```

If Ollama is stopped, run `ollama serve` in a separate terminal. On a fresh machine, install Ollama and fetch the model once with `ollama pull qwen2.5:7b`. The submission launcher enables the local Ollama endpoint for that PowerShell process. [Backend health](http://127.0.0.1:8010/health) · [Swagger UI](http://127.0.0.1:8010/docs)

## Start the frontend

In a second PowerShell window in the same directory, run the frontend and open the console. Each terminal's Ctrl+C stops its service.

```powershell
.\Start-NeuroRoute.ps1 -Service Frontend
```

Choose a prompt, select **Preview route** to inspect its score and model candidates, or select **Analyse and Execute** to run inference. The execution record contains the answer, routing explanation, DAG and provider attempts. The Runtime view reports configuration and the latest observed attempt. [Open Mission Console](http://127.0.0.1:8510/)

## Fresh Python environment

Use Python 3.11 or newer. Run these commands from this directory before starting either service. The launcher automatically selects the new environment. If PowerShell execution policy restricts local scripts, use `powershell -NoProfile -ExecutionPolicy Bypass -File .\Start-NeuroRoute.ps1 -Service Backend` or substitute `Frontend`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".\source[dev]"
.\.venv\Scripts\python.exe -m pytest .\source\tests -q
```

## Measured workloads

The three requested prompts ran sequentially through the adaptive backend, followed by three direct requests to the same model. End-to-end timing uses a monotonic client clock. Counts are prompt and completion tokens returned by Ollama. Every adaptive call completed on its first attempt, with low assessed risk and one executed reasoner node.

| Scenario | Complexity score | Input / output tokens | Adaptive time | Direct time | Direct output tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Three-sentence explanation | 10/100 · low | 39 / 91 | 26.99 s | 8.00 s | 85 |
| Distributed payment design | 28/100 · low | 51 / 1,029 | 112.67 s | 104.98 s | 913 |
| Thread-safe LRU cache | 28/100 · low | 46 / 703 | 72.69 s | 139.61 s | 982 |

Each measurement is a single observation with generation defaults. Model residency was uncontrolled, adaptive ran first, and the answers varied in length. These results do not establish a routing speedup, quality advantage or cost savings. The separate inference recorded for the video returned 81 output tokens in 9.60 seconds at the browser. Its timing includes the frontend proxy.

**Output review.** Both explanation responses contain three sentences. Both payment designs cover idempotency, retries and recovery. Both leave the atomic handling of concurrent duplicate payments underspecified. Both cache responses use a lock and an ordered dictionary. The routed response mentions a queue in its introduction, although its implementation uses an ordered dictionary. The direct implementation tries to evict an item from an empty cache at capacity zero. This is a qualitative review of the returned text, with no aggregate quality score.

## Evidence and reproduction

| Deliverable | Location |
| --- | --- |
| Prompt, assessment, provider ranking, reason, actual response, usage and timings | [Benchmark JSON](evidence/benchmarks.json), [CSV](evidence/benchmarks.csv), [direct baseline](evidence/static-baseline.json) |
| Raw API records, service health and Swagger check | [API evidence](evidence/api/), [runtime versions and health](evidence/runtime.json) |
| Isolated HTTP 503 and successful Ollama backup | [Fallback evidence](evidence/fallback.json) |
| Original suite and submission suite | [13 original tests](evidence/existing-tests.txt), [15 total tests](evidence/submission-tests.txt) |
| Startup, execution and hardware | [Backend startup](evidence/backend-stderr.log), [execution log](evidence/execution.log), [hardware](evidence/hardware.json), [model metadata](evidence/ollama-models.json), [observed CPU allocation](evidence/ollama-runtime.txt) |
| Demo and verification | [Screenshots](evidence/screenshots/), [browser check](evidence/browser-check.json), [video metadata](evidence/video-verification.json), [architecture diagram](demo/architecture.svg) |

From this directory with the project Python environment active, run `python tools/check_routes.py` to verify the original API paths. Run `python tools/measure.py` for all six benchmark calls, or `python tools/verify_fallback.py` to test a deliberately failing loopback primary and a real Ollama backup in an isolated process. Run these commands in a copy to preserve the submitted measurements, since the scripts write their results into `evidence/`.

## Recording

The MP4 combines Chrome tab screencasts of real console interactions with local explanatory visuals generated from the evidence. The edit holds readable frames and edits the inference wait. Windows speech synthesis supplies English narration. The seven chapters follow the requested timeline. The narration file includes instructions for an optional ElevenLabs version.

To reproduce the edit, use a media Python environment with Playwright and Pillow, installed Chrome, FFmpeg and FFprobe, and Windows PowerShell with System.Speech. With both services running and the benchmark and fallback evidence present, run the following from this directory. Keep media intermediates in a separate temporary directory.

```powershell
$mediaWork = Join-Path $env:TEMP 'NeuroRoute-SNH-media'
python -B tools/boards.py
.\tools\narrate.ps1 -AudioDirectory (Join-Path $mediaWork 'audio')
python -B tools/record.py (Join-Path $mediaWork 'frames')
python -B tools/edit_video.py $mediaWork
```

## Project scope

The standalone source is under `source/`. The submission runs independently of the neighboring MUSE Nova and AMD AI Factory repositories. The Mission Console uses HTML, CSS and JavaScript with a Python proxy, reusing the backend's installed dependencies. The model ranker has one eligible candidate in the normal local profile. MUSE Nova and AMD AI Factory integration remain future work.
