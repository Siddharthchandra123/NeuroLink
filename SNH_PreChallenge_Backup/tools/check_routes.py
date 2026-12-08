"""Smoke-test the original HTTP routes in the running submission profile."""
import httpx
from measure import API,BACKEND,save,log

def main():
    payload={"prompt":"Design a distributed database architecture with security checks.","request_id":"snh-route-check"}
    with httpx.Client(timeout=125,trust_env=False) as client:
        for path in ["v1/plan","v1/route","v2/assess","v2/adaptive-plan","v3/rank"]:
            req=payload if path!="v3/rank" else {"prompt":payload["prompt"],"complexity":"medium"}
            response=client.post(BACKEND+"/"+path,json=req)
            response.raise_for_status()
            save(API/(path.replace("/","-")+".json"),response.json())
        response=client.post(BACKEND+"/v3/generate",json={"prompt":"In one sentence, what does a model router do?","complexity":"low","timeout_seconds":120})
        response.raise_for_status()
        generated=response.json()
        assert generated["status"]=="completed" and generated["provider"]=="ollama" and generated["text"].strip()
        save(API/"v3-generate.json",generated)
        assert client.get("http://127.0.0.1:8510/api/health").json()==client.get(BACKEND+"/health").json()
    log("Verified v1 plan/route, v2 assess/adaptive-plan, v3 rank/generate and console proxy over HTTP.")

if __name__=="__main__":
    main()
