"""Adaptive policy and transparent answer checks for the challenge execution path."""
import json
import re
from pydantic import BaseModel, Field, ConfigDict
from .assessment import assess_request
from .contracts import RouteRequest
from .pathway_tools import terms

class Budget(BaseModel):
    model_config=ConfigDict(extra="forbid")
    input_tokens:int=Field(16000,ge=0,le=65536)
    output_tokens:int=Field(512,ge=0,le=4096)
    model_calls:int=Field(4,ge=0,le=8)
    tool_calls:int=Field(2,ge=0,le=6)
    verification_passes:int=Field(2,ge=0,le=4)
    escalations:int=Field(1,ge=0,le=2)
    seconds:float=Field(160,gt=0,le=600)
    max_cost:float|None=Field(None,ge=0)

class AdaptiveRequest(RouteRequest):
    media_base64:str|None=Field(None,max_length=3000000)
    budget:Budget|None=None
    threshold:float=Field(.85,gt=0,le=1)
    required_keys:list[str]=Field(default_factory=list,max_length=16)
    answer_tokens:int=Field(128,ge=4,le=1024)

def analyze(req):
    a=assess_request(req)
    text=req.prompt.lower()
    features={k:bool(re.search(p,text)) for k,p in {
        "coding":r"\b(python|javascript|sql|function|implement|write code|algorithm|debug|programming)\b",
        "design":r"\b(architect\w*|design|trade.?offs?|distributed|fault.tolerant|prove|derive|compare|tradeoffs|coordinate)\b",
        "math":r"\b(calculate|compute|convert|compound interest|evaluate the expression)\b|\d\s*[-+*/]\s*\d",
        "retrieval":r"\b(manual|handbook|reference lab|runtime guide|according to|knowledge base|technical document)\b",
        "summary":r"\b(summari[sz]e|summary|condense|abstract|shorten|recap)\b",
        "sensitive":r"\b(safety|clinical|backup|production|privacy|payments?|security|hazards?)\b"}.items()}
    retrieval=features["retrieval"] if req.require_retrieval is None else req.require_retrieval
    tool=features["math"] if req.require_tools is None else req.require_tools
    category=next((k for k,used in [("math",tool),("retrieval",retrieval),("coding",features["coding"]),("reasoning",features["design"]),("summary",features["summary"])] if used),"general")
    operations=len(re.findall(r"\b(and|then|also|before|after)\b|;",text))+1
    depth=sum(bool(re.search(p,text)) for p in (r"distributed|concurren|atomic",r"fault|recover|retry",r"idempoten|consisten",r"trade.?off|prove|derive"))
    risk="high" if a.risk.value=="high" else "medium" if features["sensitive"] or a.risk.value=="medium" else "low"
    increments={"base":10,"category":{"reasoning":36,"coding":30,"math":14,"retrieval":16,"summary":9}.get(category,0),
                "reasoning_depth":min(depth*6,24),"operations":min(12,3*(operations-1)),
                "context":min(12,len(text.split())//35*3),"risk":8 if risk!="low" else 0}
    score=min(100,sum(increments.values()))
    level="high" if score>=55 else "medium" if score>=30 else "low"
    needs_review=bool(req.require_verification or risk!="low" or category in {"reasoning","coding"})
    budget=req.budget or Budget(output_tokens=max(req.answer_tokens*(3 if needs_review else 2)+96,192),
                                model_calls=4 if needs_review else 3)
    return dict(category=category,complexity=level,complexity_score=score,risk=risk,risk_score={"low":10,"medium":50,"high":85}[risk],
        reasoning_depth=depth,operations=operations,context_bytes=len(req.prompt.encode()),factors=increments,
        requires_retrieval=retrieval,requires_tool=tool,requires_review=needs_review,modalities=[x.value for x in a.modalities],
        budget=budget.model_dump())

def check(answer, req, *, result=None,hits=None,review=None,truncated=False):
    checks={"nonempty":bool(answer.strip()),"complete_generation":not truncated}
    if req.required_keys or re.search(r"\bjson\b",req.prompt,re.I):
        try: obj=json.loads(answer.strip())
        except (ValueError,TypeError): obj=None
        checks["json_object"]=isinstance(obj,dict)
        checks["required_fields"]=isinstance(obj,dict) and all(k in obj and obj[k] is not None for k in req.required_keys)
    if result is not None:
        values=re.findall(r"(?<!\w)-?\d+(?:\.\d+)?",answer.replace(",",""))
        checks["numeric_result"]=bool(values and abs(float(values[-1])-result["value"])<=max(.005,abs(result["value"])*1e-7))
    if hits is not None:
        checks["grounded_quote"]=bool(hits and hits[0]["source"] in answer and hits[0]["passage"].lower() in answer.lower())
    one_word=bool(re.search(r"\bone word\b",req.prompt,re.I))
    if one_word:
        checks["one_word"]=len(re.findall(r"\b[\w-]+\b",answer))==1
    count=re.search(r"\b(one|two|three) (?:short |brief )?sentences?\b",req.prompt,re.I)
    if count:
        checks["sentence_count"]=len([s for s in re.split(r"(?<=[.!?])\s+",answer.strip()) if s])=={"one":1,"two":2,"three":3}[count[1].lower()]
    if review is not None: checks["review_passed"]=review=="PASS"
    mandatory=all(checks.values())
    if len(terms(req.prompt))>=7 and not one_word and result is None and hits is None:
        checks["topic_overlap"]=bool(terms(answer) & terms(req.prompt))
    failed=[k for k,v in checks.items() if not v]
    score=sum(checks.values())/len(checks)
    return {"score":round(score,4),"factors":checks,"deficiencies":failed,"method":"fraction of applicable checks passed",
            "verified":mandatory,"action":"accept" if mandatory and score>=req.threshold else "revise",
            "scope":"Available checks only; factual correctness of open-domain responses is uncalibrated."}
