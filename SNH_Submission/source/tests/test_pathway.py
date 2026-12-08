"""Controlled orchestration tests. Live model runs are recorded by the integration script."""
import asyncio
import pytest
from fastapi.testclient import TestClient
from neuroroute.api import app
from neuroroute import pathway
from neuroroute.pathway_policy import AdaptiveRequest, Budget, analyze, check
from neuroroute.pathway_tools import calculate, search
from neuroroute.provider_models import ModelRegistry, ModelSpec
from neuroroute.providers.base import GenerationResult, ProviderError
from neuroroute.executor import topological_order

@pytest.mark.parametrize("prompt,expected",[
    ("Compute (9 + 5) * 3",42),("Convert 3.5 km to m.",3500),
    ("Calculate compound interest on ₹50,000 at 8% annually for five years.",23466.4)])
def test_tools(prompt,expected):
    assert calculate(prompt)["value"]==expected

@pytest.mark.parametrize("prompt",["Calculate 9 ** 999","Compute open('data')","Convert 1 kg to km"])
def test_restricted_tools(prompt):
    with pytest.raises((ValueError,SyntaxError)): calculate(prompt)

def test_grounding():
    req=AdaptiveRequest(prompt="According to the runtime guide, what is telemetry retention?")
    hits=search(req.prompt)
    assert hits[0]["source"]=="runtime-guide#1"
    assert check(hits[0]["passage"]+" [runtime-guide#1]",req,hits=hits)["verified"]
    assert not check("96 hours [runtime-guide#1]",req,hits=hits)["verified"]

@pytest.mark.parametrize("prompt,category",[
    ("Name the author of Hamlet.","general"),("Condense this abstract into two sentences.","summary"),
    ("Compare consensus trade-offs during distributed network recovery.","reasoning"),
    ("Write a Python function to reverse an array.","coding"),("Compute 17 * 31","math"),
    ("According to the handbook, where is the archive?","retrieval")])
def test_category(prompt,category):
    assert analyze(AdaptiveRequest(prompt=prompt))["category"]==category

def test_confidence_checks():
    req=AdaptiveRequest(prompt="Return a JSON object for this report",required_keys=["result"])
    assert check('{"result":7}',req)["verified"]
    assert not check("7",req)["verified"]
    assert not check('{"other":7}',req)["verified"]
    assert not check("19",req,result={"value":20})["verified"]

@pytest.fixture
def providers(monkeypatch):
    calls=[]
    async def registry():
        return ModelRegistry([ModelSpec(name,"ollama",name,tasks=tasks,context_limit=4096,cost_tier=pathway.PROFILES[name],verifier=name==pathway.STRONG)
                              for name,tasks in pathway.TASKS.items()])
    class Adapter:
        async def generate(self,**params):
            calls.append(params)
            if "Force provider error" in params["prompt"] and params["model"]==pathway.LIGHT: raise ProviderError("controlled")
            if "Delay response" in params["prompt"]: await asyncio.sleep(2)
            result=GenerationResult("ollama",params["model"],"unstructured" if params["model"]==pathway.LIGHT else '{"result":7}',12,4)
            result.finish_reason="stop"
            return result
    monkeypatch.setattr(pathway,"registry",registry)
    monkeypatch.setattr(pathway,"adapter_for",lambda _:Adapter())
    return calls

def test_graph_and_escalation(providers):
    with TestClient(app) as client:
        preview=client.post("/v4/preview",json={"prompt":"Convert 3.5 km to m."}).json()
        assert [n["component"] for n in preview["nodes"]]==["assessment","tool_agent","reasoner","verifier","confidence","final_response"]
        result=client.post("/v4/execute",json={"prompt":"Return JSON for this report", "required_keys":["result"]}).json()
        assert result["termination"]=="accepted"
        assert [x["model"] for x in providers]==[pathway.LIGHT,pathway.STRONG]
        assert result["rounds"][1]["cause"]=="confidence_escalation"
        assert len({r["graph_id"] for r in result["rounds"]})==2
        assert result["rounds"][0]["confidence"]["score"]<result["rounds"][1]["confidence"]["score"]

def test_provider_fallback(providers):
    with TestClient(app) as client:
        result=client.post("/v4/execute",json={"prompt":"Force provider error"}).json()
        assert result["attempts"][0]["cause"]=="provider_fallback"
        assert result["attempts"][1]["status"]=="success"
        assert result["rounds"][0]["cause"]=="initial"

@pytest.mark.parametrize("limits,reason",[
    ({"model_calls":0},"budget_model_calls"),({"output_tokens":0},"budget_output_tokens"),({"input_tokens":0},"budget_input_tokens"),
    ({"seconds":.12},"budget_seconds"),({"max_cost":.01},"unpriced_provider")])
def test_enforced_limits(providers,limits,reason):
    with TestClient(app) as client:
        result=client.post("/v4/execute",json={"prompt":"Delay response","budget":limits}).json()
        assert result["termination"]==reason
        if "seconds" not in limits: assert providers==[]

def test_legacy_compatibility(providers):
    with TestClient(app) as client:
        for endpoint in ("/health","/v3/models","/openapi.json"):
            assert client.get(endpoint).status_code==200
        for endpoint in ("/v1/plan","/v2/assess","/mission/preview"):
            assert client.post(endpoint,json={"prompt":"Hello"}).status_code==200
