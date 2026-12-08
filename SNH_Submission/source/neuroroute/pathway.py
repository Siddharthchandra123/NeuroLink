"""Bounded execution rounds over the core RoutePlan, DAGExecutor and provider adapter."""
import asyncio
import json
import os
from dataclasses import asdict
from datetime import datetime,timezone
from pathlib import Path
from time import perf_counter
from uuid import uuid4
import httpx
from fastapi import APIRouter,HTTPException
from .contracts import Component,PlanNode
from .executor import DAGExecutor,topological_order
from .planner import build_plan
from .provider_models import ModelRegistry,ModelSpec
from .providers import adapter_for,ProviderError
from .pathway_policy import AdaptiveRequest,analyze,check
from .pathway_tools import calculate,search
from .telemetry import telemetry

router=APIRouter(prefix="/v4",tags=["Adaptive pathways"])
BASE="http://127.0.0.1:11434/v1"
LIGHT="qwen2.5:0.5b"
STRONG="qwen2.5:7b"
CODER="qwen2.5-coder:3b"
TASKS={LIGHT:("general","math","retrieval","summary"),STRONG:("reasoning","verification","general"),CODER:("coding",)}
PROFILES={LIGHT:1,CODER:2,STRONG:3}

async def registry():
    async with httpx.AsyncClient(timeout=4,trust_env=False) as client:
        try:
            res=await client.get(BASE.removesuffix("/v1")+"/api/tags")
            res.raise_for_status()
        except httpx.HTTPError as ex:
            raise HTTPException(503,"Local Ollama model catalog unavailable") from ex
    specs=[]
    for entry in res.json().get("models",[]):
        name=entry["name"]
        if name in TASKS:
            specs.append(ModelSpec(name,"ollama",name, cost_tier=PROFILES[name],tasks=TASKS[name],
                context_limit=min(4096,entry.get("details",{}).get("context_length") or 4096),
                verifier=name==STRONG))
    return ModelRegistry(specs)

def candidates(a,reg,revision=False):
    role="reasoning" if revision or a["complexity"]=="high" and a["category"]!="coding" else a["category"]
    return sorted(reg.candidates("text"),key=lambda m:(role not in m.tasks,
        0 if role in {"coding","reasoning"} or a["risk"]=="low" else -m.cost_tier,m.cost_tier,m.model_name))

def graph(req,a,models,revision=False):
    plan=build_plan(req)
    steps=[(Component.ESCALATION if revision else Component.ASSESS,{})]
    if not revision:
        if req.attachments: steps.append((Component.AUDIO if req.attachments[0].media_type.startswith("audio/") else Component.VISION,{}))
        if a["requires_retrieval"]: steps.append((Component.RETRIEVAL,{"tool":"local_search"}))
        if a["requires_tool"]: steps.append((Component.TOOL_AGENT,{"tool":"calculator / unit conversion"}))
    steps.append((Component.REASONER,{"model":models[0].model_name if models else None,"role":a["category"]}))
    if a["requires_review"] or a["requires_tool"] or a["requires_retrieval"] or req.required_keys:
        steps.append((Component.VERIFIER,{"mode":"model review" if a["requires_review"] else "deterministic"}))
    steps.extend([(Component.CONFIDENCE,{}),(Component.OUTPUT,{})])
    nodes=[]
    for comp,config in steps:
        nodes.append(PlanNode(id=f"n{len(nodes)+1}_{comp.value}",component=comp,config=config,
                              depends_on=[nodes[-1].id] if nodes else []))
    topological_order(nodes)
    return plan.model_copy(update={"nodes":nodes})

class BudgetStop(Exception): pass

class Meter:
    def __init__(self,limits):
        self.limits=limits
        self.start=perf_counter()
        self.used=dict.fromkeys(("input_tokens","output_tokens","model_calls","tool_calls","verification_passes","escalations"),0)
        self.actual_input=self.actual_output=0
        self.unknown_calls=0
        self.attempts=[]
    def spend(self,key,n=1):
        if self.used[key]+n>self.limits[key]: raise BudgetStop(key)
        self.used[key]+=n
    def remaining_seconds(self): return max(0,self.limits["seconds"]-(perf_counter()-self.start))
    def snapshot(self):
        usage={**self.used,"seconds":perf_counter()-self.start,"max_cost":None}
        return {"allocated":self.limits,"consumed":usage,"remaining":{k:max(0,v-usage[k]) if usage[k] is not None and v is not None else None for k,v in self.limits.items()},
                "reported_input_tokens":self.actual_input,"reported_output_tokens":self.actual_output,
                "unreported_calls":self.unknown_calls,"monetary_cost":None}
    async def call(self,model,prompt,cap,role):
        # Upper bound on BPE text tokens from UTF-8 bytes, plus Qwen chat framing.
        bound=len(prompt.encode())+64
        if bound>self.limits["input_tokens"]-self.used["input_tokens"]: raise BudgetStop("input_tokens")
        cap=min(cap,self.limits["output_tokens"]-self.used["output_tokens"])
        if bound+cap>(model.context_limit or 4096): raise BudgetStop("context_limit")
        if cap<1: raise BudgetStop("output_tokens")
        if self.remaining_seconds()<=0: raise BudgetStop("seconds")
        self.spend("model_calls")
        self.spend("input_tokens",bound)
        self.spend("output_tokens",cap)
        start=perf_counter()
        attempt={"role":role,"provider":model.provider,"model":model.model_name,"at":datetime.now(timezone.utc).isoformat()}
        self.attempts.append(attempt)
        try:
            async with asyncio.timeout(self.remaining_seconds()):
                out=await adapter_for(model.provider).generate(model=model.model_name,prompt=prompt,api_key=None,
                    base_url=BASE,timeout=self.remaining_seconds(),max_tokens=cap,deterministic=True)
            attempt.update(status="success",model=out.model,input_tokens=out.input_tokens,output_tokens=out.output_tokens)
            if out.input_tokens is not None:
                self.used["input_tokens"]+=out.input_tokens-bound
                self.actual_input+=out.input_tokens
            if out.output_tokens is not None:
                self.used["output_tokens"]+=out.output_tokens-cap
                self.actual_output+=out.output_tokens
            return out
        except BaseException:
            self.unknown_calls+=1
            attempt["status"]="failed"
            raise
        finally: attempt["duration_ms"]=(perf_counter()-start)*1000

async def describe(req):
    a=analyze(req)
    reg=await registry()
    models=candidates(a,reg)
    return a,reg,models

@router.get("/registry")
async def catalog():
    return {"models":(await registry()).list_all(),"tools":["calculator","unit_conversion","local_search"],
            "monetary_cost":None}

@router.post("/preview")
async def preview(req:AdaptiveRequest):
    a,reg,models=await describe(req)
    return {"assessment":a,"nodes":graph(req,a,models).nodes,"candidates":[asdict(m) for m in models]}

@router.post("/execute")
async def execute(req:AdaptiveRequest):
    start=perf_counter()
    req=req.model_copy(update={"request_id":req.request_id or str(uuid4())})
    a=analyze(req)
    meter=Meter(a["budget"])
    rounds=[]
    best=None
    hits=None
    calculation=None
    media=None
    reason="no_eligible_model"
    deficits=[]
    try:
        async with asyncio.timeout(meter.remaining_seconds()):
            reg=await registry()
            if a["risk"]=="high": raise BudgetStop("approval_required")
            if meter.limits["max_cost"] is not None: raise BudgetStop("unpriced_provider")
            if req.attachments and (len(req.attachments)!=1 or not req.media_base64): raise BudgetStop("unsupported_attachment")
            if req.media_base64 and not req.attachments: raise BudgetStop("missing_media_type")
            for index in range(meter.limits["escalations"]+1):
                models=candidates(a,reg,index>0)
                if not models: break
                if index: meter.spend("escalations")
                plan=graph(req,a,models,index>0)
                run={"graph_id":f"{req.request_id}/{index+1}","nodes":[n.model_dump() for n in plan.nodes],
                     "events":[],"cause":"confidence_escalation" if index else "initial"}
                if not index and a["category"] not in models[0].tasks and not any(a["category"] in m.tasks for m in models):
                    run["cause"]="capability_escalation"
                    run["reason"]="No installed specialist declares the assessed task category."
                rounds.append(run)
                answer=None
                review=None
                confidence=None
                stop=None
                async def handle(request,ctx):
                    nonlocal hits,calculation,answer,review,confidence,media,stop,best
                    node=ctx["node"]; kind=node["component"]
                    event={"node_id":node["id"],"at":datetime.now(timezone.utc).isoformat(),"component":kind}
                    run["events"].append(event)
                    tick=perf_counter()
                    try:
                        if kind=="assessment": return {"category":a["category"],"risk":a["risk"]}
                        if kind=="escalation": return {"failed_checks":deficits}
                        if kind in ("vision","audio"):
                            from .perception import perceive
                            meter.spend("model_calls")
                            if kind=="audio": meter.spend("output_tokens",68)
                            media=await perceive(req,kind,meter.remaining_seconds())
                            if kind=="audio": meter.used["output_tokens"]+=media["decoder_tokens"]-68
                            return media
                        if kind=="retrieval":
                            meter.spend("tool_calls")
                            hits=search(req.prompt)
                            return hits
                        if kind=="tool_agent":
                            meter.spend("tool_calls")
                            calculation=calculate(req.prompt)
                            return calculation
                        if kind=="reasoner":
                            prompt=request.prompt+"\nAnswer directly and concisely."
                            if req.required_keys: prompt+="\nReturn only a JSON object with these keys: "+json.dumps(req.required_keys)
                            if hits is not None: prompt+="\nQuote the relevant line verbatim, including its bracketed source.\n"+"\n".join("["+h["source"]+"] "+h["passage"] for h in hits)
                            if calculation: prompt+="\nCalculator output: "+json.dumps(calculation)+". End with the numeric result."
                            if media: prompt+="\nObserved input: "+json.dumps(media)
                            if index: prompt+="\nRevise the previous answer. Failed checks: "+", ".join(deficits)+"\nPrevious answer: "+(best["text"][:1000] if best else "")
                            for m in models:
                                try:
                                    answer=await meter.call(m,prompt,req.answer_tokens,"revision" if index else "answer")
                                    if best is None:
                                        best={"text":answer.text,"model":answer.model,"provider":answer.provider,"confidence":None}
                                    return {"model":answer.model,"provider":answer.provider}
                                except ProviderError:
                                    meter.attempts[-1]["cause"]="provider_fallback"
                            raise RuntimeError("All eligible provider calls failed")
                        if kind=="verifier":
                            meter.spend("verification_passes")
                            if a["requires_review"]:
                                reviewer=next((m for m in reg.candidates() if m.verifier),None)
                                if reviewer:
                                    out=await meter.call(reviewer,"Evaluate the following answer for correctness, relevance and completeness. Reply with PASS or FAIL only.\nTask: "+req.prompt+"\nAnswer: "+answer.text,8,"review")
                                    review="PASS" if out.text.strip().rstrip(".").upper()=="PASS" else "FAIL"
                                else: review="UNAVAILABLE"
                            evidence=check(answer.text,req,result=calculation,hits=hits,review=review,truncated=answer.finish_reason=="length")
                            return evidence
                        if kind=="confidence":
                            confidence=check(answer.text,req,result=calculation,hits=hits,review=review,truncated=answer.finish_reason=="length")
                            return confidence
                        return {"decision":"accept" if confidence["verified"] and confidence["score"]>=req.threshold else "revise"}
                    except BudgetStop as ex:
                        stop=str(ex)
                        raise
                    finally: event["duration_ms"]=(perf_counter()-tick)*1000
                executed=await DAGExecutor({n.component.value:handle for n in plan.nodes}).execute(req,plan)
                run["results"]=[r.model_dump() for r in executed.results]
                run["confidence"]=confidence
                if answer:
                    item={"text":answer.text,"model":answer.model,"provider":answer.provider,"confidence":confidence}
                    if best is None or confidence and confidence["score"]>=(best["confidence"] or {"score":-1})["score"]: best=item
                if stop: reason="budget_"+stop; break
                if executed.status!="completed": reason="execution_failed"; break
                if confidence["verified"] and confidence["score"]>=req.threshold: reason="accepted"; break
                deficits=confidence["deficiencies"]
                reason="budget_escalations"
    except (TimeoutError,asyncio.TimeoutError): reason="budget_seconds"
    except BudgetStop as ex: reason=str(ex)
    duration=(perf_counter()-start)*1000
    telemetry.record("adaptive_termination",req.request_id,{"reason":reason,"rounds":len(rounds),"duration_ms":duration})
    return {"request_id":req.request_id,"assessment":a,"rounds":rounds,"answer":best,
            "termination":reason,"budget":meter.snapshot(),"attempts":meter.attempts,"duration_ms":duration,
            "retrieval":hits,"tool":calculation,"media":media}

@router.get("/benchmark")
async def benchmark():
    path=Path(__file__).resolve().parents[2]/"evidence"/"final"/"summary.json"
    if not path.exists(): raise HTTPException(404,"Benchmark has not been run.")
    return json.loads(path.read_text(encoding="utf-8"))

@router.get("/examples")
async def recorded_fallback():
    path=Path(__file__).resolve().parents[2]/"evidence"/"fallback.json"
    return json.loads(path.read_text(encoding="utf-8"))
