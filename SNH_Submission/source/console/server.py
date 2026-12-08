from pathlib import Path
import httpx
import os
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
assets = Path(__file__).parent / "static"
app.mount("/assets", StaticFiles(directory=assets), name="assets")
paths = {"GET": {"health", "v3/providers/status", "v3/telemetry/recent"},
         "POST": {"mission/preview", "mission/execute"}}
paths["GET"].update({"v4/registry","v4/benchmark","v4/examples"})
paths["POST"].update({"v4/preview","v4/execute"})

@app.get("/")
async def home():
    return FileResponse(assets / "index.html")

@app.api_route("/api/{path:path}", methods=["GET","POST"])
async def proxy(path: str, request: Request):
    if path not in paths[request.method]:
        raise HTTPException(404)
    if request.method == "POST" and request.headers.get("content-type","").split(";")[0] != "application/json":
        raise HTTPException(415)
    try:
        async with httpx.AsyncClient(timeout=660, trust_env=False) as client:
            result = await client.request(request.method, os.getenv("NEUROROUTE_BACKEND","http://127.0.0.1:8010") + "/" + path,
                content=await request.body(), headers={"Content-Type":"application/json"})
    except httpx.RequestError:
        raise HTTPException(502, "NeuroRoute backend is unreachable. Check port 8010.")
    return Response(result.content, result.status_code, media_type="application/json")
