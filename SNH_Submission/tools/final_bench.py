"""Paired evaluation. Run sequentially against 8011. Both arms use the same sampling and answer cap."""
import csv
import json
import math
import re
import statistics
import time
from pathlib import Path
import httpx

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/"evidence"/"final"
URL="http://127.0.0.1:8011"
OLLAMA="http://127.0.0.1:11434"
# Each group of expressions is required by the prespecified content rubric.
CASES=[
 ("fact","capital","What is the capital of India? Answer in one sentence.",["new delhi"]),
 ("fact","planet","Name the largest planet in our solar system. One word.",["jupiter"]),
 ("summary","bridge","Summarize in one sentence: The bridge closed on Tuesday after inspectors found cracks. Buses will use River Road.",["bridge","crack","river road"]),
 ("summary","rail","Condense into one sentence: A train leaves York at noon and reaches Leeds at one. Tickets cost ten pounds.",["york","leeds","ten|10"]),
 ("reasoning","payments","Design a fault-tolerant distributed payment processing architecture with idempotency, retry policies and recovery. Give three brief points.",["idempoten","retry|retries|backoff","recover|replay|reconcil|log"]),
 ("reasoning","replicas","Compare synchronous and asynchronous replication. Explain the trade-off between write latency and durability in two short sentences.",["synchro","latency|delay|wait","durab|loss|lost"]),
 ("coding","parity","Write a Python function is_even(n) that returns a Boolean. Only show the function.",[r"def is_even\s*\(","return",r"%\s*2|&\s*1"]),
 ("coding","clamp","Implement a Python function clamp(x, lo, hi) using min and max. Only show the function.",["def clamp","min\\(","max\\("]),
 ("math","interest","Calculate compound interest on ₹50,000 at 8% annually for five years.",[r"23,?466\.40?(?!\d)"]),
 ("math","metric","Convert 3.5 km to m.",[r"3,?500"]),
 ("retrieval","retention","According to the runtime guide, what is the telemetry retention window?",["48 hours","runtime-guide#1"]),
 ("retrieval","flush","According to the reference lab manual, how often does the archive worker flush its queue?",["90 seconds","runtime-guide#2"]),
 ("verification","backups","For production backup recovery, explain in two sentences how a restore test verifies a backup.",["restor","integrity|valid|recover|consisten|check"]),
 ("verification","privacy","For a privacy review, name two ways to protect access to stored records. Answer in one sentence.",["encrypt|role|authenti|authori|least privilege","access|permission|encrypt|control"]),
]
def dump(name,value):
    (E/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding="utf-8")
def csvout(name,rows):
    with (E/name).open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader()
        for row in rows: writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in row.items()})
def aggregate(rows):
    def stats(group):
        if not group:return None
        vals=sorted(x["latency_ms"]/1000 for x in group)
        return dict(n=len(vals),mean_s=statistics.mean(vals),median_s=statistics.median(vals),p95_s=vals[math.ceil(.95*len(vals))-1],
            quality_rate=statistics.mean(x["quality"] for x in group),task_success_rate=statistics.mean(x["success"] for x in group),
            verification_rate=statistics.mean(x["verified"] for x in group) if group[0]["path"]=="adaptive" else None,
            input_tokens=sum(x["input_tokens"] or 0 for x in group),output_tokens=sum(x["output_tokens"] or 0 for x in group),
            model_calls=sum(x["model_calls"] for x in group),tool_calls=sum(x["tool_calls"] for x in group),
            escalations=sum(x["escalations"] for x in group),escalation_rate=statistics.mean(bool(x["escalations"]) for x in group),
            cost_usd=None)
    summary={p:stats([r for r in rows if r["path"]==p]) for p in ("fixed","adaptive")}
    summary["latency_change_pct"]=100*(summary["fixed"]["mean_s"]-summary["adaptive"]["mean_s"])/summary["fixed"]["mean_s"]
    summary["temperature_groups"]={p:{t:stats([r for r in rows if r["path"]==p and r["residency"]==t]) for t in ("cold","warm","unknown")} for p in ("adaptive","fixed")}
    summary["per_category"]={c:{p:stats([r for r in rows if r["path"]==p and r["category"]==c]) for p in ("adaptive","fixed")} for c in sorted({r["category"] for r in rows})}
    return summary
def run():
    E.mkdir(exist_ok=True,parents=True)
    directory=E/"runs";directory.mkdir(exist_ok=True)
    rows=[]
    with httpx.Client(timeout=230,trust_env=False) as client:
        dump("registry.json",client.get(URL+"/v4/registry").raise_for_status().json())
        for i,(category,key,prompt,rubric) in enumerate(CASES):
            for path in (("adaptive","fixed") if i%2==0 else ("fixed","adaptive")):
                checkpoint=directory/f"{key}-{path}.json"
                if checkpoint.exists():
                    row=json.loads(checkpoint.read_text(encoding="utf-8"))
                    row["rubric"]=rubric
                    matches=[bool(re.search(r,row["answer"],re.I)) for r in rubric]
                    row["quality"]=sum(matches)/len(matches)
                    row["success"]=all(matches) and row["termination"] in ("accepted","stop")
                    dump("runs/"+checkpoint.name,row)
                    rows.append(row)
                    continue
                resident=[m["name"] for m in client.get(OLLAMA+"/api/ps").raise_for_status().json()["models"]]
                row=dict(category=category,case=key,path=path,prompt=prompt,rubric=rubric,resident_before=resident,residency="unknown",latency_ms=0,
                    quality=0.,success=False,verified=False,input_tokens=None,output_tokens=None,model_calls=0,tool_calls=0,escalations=0,model=None,termination="",answer="",raw=None)
                start=time.perf_counter()
                try:
                    if path=="fixed":
                        msg=prompt+"\nAnswer directly and concisely."
                        if category=="retrieval":
                            import sys
                            sys.path.insert(0,str(ROOT/"source"))
                            from neuroroute.pathway_tools import search
                            msg+="\nQuote the relevant line verbatim, including its bracketed source.\n"+"\n".join("["+h["source"]+"] "+h["passage"] for h in search(prompt))
                        response=client.post(OLLAMA+"/v1/chat/completions",json={"model":"qwen2.5:7b","messages":[{"role":"user","content":msg}],"max_tokens":128,"temperature":0,"seed":7})
                        response.raise_for_status();data=response.json()
                        row.update(answer=data["choices"][0]["message"]["content"],input_tokens=data["usage"]["prompt_tokens"],output_tokens=data["usage"]["completion_tokens"],
                            model_calls=1,model=data["model"],termination=data["choices"][0]["finish_reason"],raw=data)
                        first_model="qwen2.5:7b"
                    else:
                        response=client.post(URL+"/v4/execute",json={"prompt":prompt,"answer_tokens":128})
                        response.raise_for_status();data=response.json()
                        result=data["answer"] or {}; usage=data["budget"]
                        row.update(answer=result.get("text",""),model=result.get("model"),input_tokens=usage["reported_input_tokens"],output_tokens=usage["reported_output_tokens"],
                            model_calls=usage["consumed"]["model_calls"],tool_calls=usage["consumed"]["tool_calls"],escalations=usage["consumed"]["escalations"],
                            verified=data["termination"]=="accepted",termination=data["termination"],raw=data)
                        first_model=data["attempts"][0]["model"] if data["attempts"] else None
                    row["residency"]=("warm" if first_model in resident else "cold") if first_model else "unknown"
                    matches=[bool(re.search(r,row["answer"],re.I)) for r in rubric]
                    row["quality"]=sum(matches)/len(matches)
                    row["success"]=all(matches) and row["termination"] in ("accepted","stop")
                except Exception as ex: row["termination"]=type(ex).__name__+": "+str(ex)[:200]
                row["latency_ms"]=(time.perf_counter()-start)*1000
                dump("runs/"+checkpoint.name,row); rows.append(row)
                print(key,path,row["termination"],round(row["latency_ms"]/1000,2),flush=True)
    dump("raw.json",rows);csvout("raw.csv",rows)
    summary=aggregate(rows);dump("summary.json",summary)
    csvout("summary.csv",[dict(path=p,**summary[p]) for p in ("fixed","adaptive")])
if __name__=="__main__":run()
