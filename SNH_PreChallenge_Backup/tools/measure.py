"""Run the three submission prompts sequentially against loopback services."""
import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
API = EVIDENCE / "api"
PROMPTS = {
    "simple": "What is artificial intelligence? Explain in three sentences.",
    "reasoning": "Design a fault-tolerant distributed payment processing system with idempotency, retry policies and failure recovery.",
    "coding": "Implement a thread-safe LRU cache in Python and explain its time and space complexity.",
}
BACKEND = "http://127.0.0.1:8010"
OLLAMA = "http://127.0.0.1:11434"

def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def save_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in row.items()})

def log(message):
    with (EVIDENCE / "execution.log").open("a", encoding="utf-8") as file:
        print(datetime.now(timezone.utc).isoformat(), message, file=file)
    print(message, flush=True)

def compare(client, name, prompt):
    start = time.perf_counter()
    response = client.post(OLLAMA + "/v1/chat/completions", json={
        "model": "qwen2.5:7b", "messages": [{"role":"user","content":prompt}]})
    elapsed = (time.perf_counter() - start) * 1000
    response.raise_for_status()
    data = response.json()
    save(API / f"{name}-static.json", data)
    return {"scenario":name, "prompt":prompt, "model":data["model"], "latency_ms":elapsed,
            "usage":data.get("usage"), "text":data["choices"][0]["message"]["content"]}

def run(client, name, prompt):
    start = time.perf_counter()
    response = client.post(BACKEND + "/mission/execute", json={"prompt":prompt})
    elapsed = (time.perf_counter()-start)*1000
    response.raise_for_status()
    data = response.json()
    save(API / f"{name}-adaptive.json", data)
    plan, gen = data["plan"], data["generation"] or {}
    assessment = plan["assessment"]
    return dict(scenario=name, prompt=prompt, request_id=plan["request_id"], status=data["status"],
        complexity=assessment["complexity"], complexity_score=assessment["complexity_score"],
        risk=assessment["risk"], required_capabilities=[n["component"] for n in plan["nodes"]],
        provider=gen.get("provider"), model=gen.get("model"), routing_explanation=assessment["rationale"],
        recommendation=data["recommendation"], candidates=data["candidates"],
        input_tokens=gen.get("input_tokens"), output_tokens=gen.get("output_tokens"),
        end_to_end_ms=elapsed, backend_ms=data["duration_ms"], provider_ms=gen.get("latency_ms"),
        attempts=data["attempts"], fallback_count=gen.get("fallback_count"), response=gen.get("text"))

def main():
    API.mkdir(exist_ok=True, parents=True)
    rows, baseline = [], []
    with httpx.Client(timeout=660, trust_env=False) as client:
        for path, name in [("/health","health"),("/openapi.json","openapi"),("/v3/models","models"),
                           ("/v3/providers/status","provider-status"),("/v2/capabilities","capabilities")]:
            result = client.get(BACKEND+path)
            result.raise_for_status()
            save(API / f"{name}.json",result.json())
        docs = client.get(BACKEND+"/docs")
        save(API/"swagger.json",dict(status=docs.status_code, swagger_ui="SwaggerUIBundle" in docs.text))
        for name, prompt in PROMPTS.items():
            log(f"Starting adaptive {name}")
            rows.append(run(client,name,prompt))
            save(EVIDENCE/"benchmarks.json",rows)
            save_csv(EVIDENCE/"benchmarks.csv",rows)
            log(f"{name}: {rows[-1]['status']}, {rows[-1]['end_to_end_ms']:.1f} ms")
        for name,prompt in PROMPTS.items():
            log(f"Starting direct baseline {name}")
            baseline.append(compare(client,name,prompt))
            save(EVIDENCE/"static-baseline.json",baseline)
            save_csv(EVIDENCE/"static-baseline.csv",baseline)
        for path,name in [("/v3/telemetry/recent","provider-telemetry"),("/v1/telemetry/recent","execution-telemetry")]:
            save(API/f"{name}.json",client.get(BACKEND+path).json())
    log("Direct and routed workloads captured.")

if __name__ == "__main__":
    main()
