"""Exercise the real fallback loop in an isolated registry, using loopback only."""
import asyncio
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
import sys
from threading import Thread
from measure import EVIDENCE, ROOT, save, log
sys.path.insert(0, str(ROOT/"source"))
from neuroroute.provider_intelligence import generate_with_fallback, recent_provider_events
from neuroroute.provider_models import ModelRegistry, ModelSpec

class Unavailable(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length",0)))
        self.send_response(503)
        self.end_headers()
        self.wfile.write(b"Controlled fallback test")
    def log_message(self, *_):
        pass

async def main():
    with HTTPServer(("127.0.0.1",0), Unavailable) as stub:
        Thread(target=stub.serve_forever, daemon=True).start()
        os.environ["SNH_TEST_PRIMARY"] = f"http://127.0.0.1:{stub.server_port}/v1"
        os.environ["SNH_TEST_BACKUP"] = "http://127.0.0.1:11434/v1"
        registry = ModelRegistry([
            ModelSpec("controlled_primary","openai","test-primary",base_url_env="SNH_TEST_PRIMARY"),
            ModelSpec("local_backup","ollama","qwen2.5:7b",cost_tier=1,latency_tier=3,base_url_env="SNH_TEST_BACKUP")])
        prompt = "In one short sentence, explain why a routing system uses a fallback."
        try:
            result = await generate_with_fallback(prompt, registry=registry, timeout=600)
        finally:
            stub.shutdown()
    events = recent_provider_events()
    assert [e["status"] for e in events] == ["failure","success"]
    assert result.fallback_count == 1 and result.text.strip()
    save(EVIDENCE/"fallback.json",{"setup":"Isolated process. Primary is a loopback HTTP 503 fixture. Backup is real Ollama.",
        "prompt":prompt,"attempts":events,"generation":vars(result)})
    log("Controlled primary returned HTTP 503. Real Ollama backup succeeded.")

if __name__ == "__main__":
    asyncio.run(main())
