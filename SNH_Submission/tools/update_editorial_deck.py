"""Update editable text in the supplied original Open XML package, preserving slide geometry and masters."""
import argparse,json,re,zipfile
from pathlib import Path
from lxml import etree

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/"evidence"/"final"
def main(source):
    summary=json.loads((E/"summary.json").read_text(encoding="utf-8"))
    rows=json.loads((E/"raw.json").read_text(encoding="utf-8"))
    f,a=summary["fixed"],summary["adaptive"]
    capital=next(x for x in rows if x["case"]=="capital" and x["path"]=="adaptive")
    median_delta=(f["median_s"]-a["median_s"])/f["median_s"]
    replacements={
      1:{2:"Self-Optimizing AI Inference Architecture",4:"SNH 2026"},
      2:{1:"Fixed inference uses a single path",9:"Task-aware models, tools and compute",10:"Challenge: design an adaptive computational pathway for each request"},
      3:{1:"Each request gets a computational pathway",5:"Complexity and risk",6:"Dynamic graph planner",7:"Checked response",8:"Qwen 2.5 0.5B",9:"Qwen 2.5 7B",10:"Qwen Coder 3B",11:"Confidence checks may schedule a new, budgeted execution round."},
      4:{1:"Three workloads select three real models",5:"Identify India's capital",6:"Qwen 2.5 0.5B",8:"Design payment recovery",9:"Qwen 2.5 7B",11:"Write a Python function",12:"Qwen Coder 3B",13:"The planner adds retrieval, calculation and verification when needed."},
      5:{1:"Median latency fell while the mean rose",4:f"{median_delta:.1%}",5:"Lower median latency",6:f"{-summary['latency_change_pct']:.1f}%",7:"Higher mean latency",8:"Mean latency (seconds)",9:"Rubric coverage",10:f"Fixed {f['mean_s']:.2f} s / {f['quality_rate']:.1%}    Adaptive {a['mean_s']:.2f} s / {a['quality_rate']:.1%}",11:"14 paired prompts. Both paths passed 13 tasks. Monetary cost unavailable."},
      6:{1:"The runtime builds and executes a DAG",5:"Assess and budget",6:"Plan tool and model calls",7:"Run graph and verify",8:"Accept or escalate"},
      7:{1:"A failed check can trigger another round",4:"Initial execution",5:"Response checks",6:"Stronger model",7:"Budget check",8:"Accept or stop",9:"Grounding case improved from 0.67 to 1.00. Scores measure checks passed."},
      8:{1:"The local stack runs on CPU",5:"Ollama models",6:"Calculator",7:"Local knowledge",8:"Model review",9:"Python / FastAPI / REST / DAG executor"},
      9:{1:"The console shows what ran",5:"Three installed profiles",7:"Complexity, risk and capability",9:"Conditional DAG nodes",11:"Fallback and confidence escalation",13:"Per-node timing and token usage"},
      10:{1:"Verified execution and remaining work",5:"Dynamic DAG",6:"Verified",8:"Retrieval and tools",9:"Verified",11:"Budget and revision",12:"Verified",14:"MUSE Nova",15:"Planned",17:"AMD AI Factory",18:"Planned",19:"Next: larger evaluation and confidence calibration."},
      11:{1:"The demonstration follows real requests",7:"Introduce challenge",8:"01:15",9:"Switch models",10:"01:55",11:"Retrieve and calculate",12:"02:30",13:"Verify and escalate",14:"03:40",15:"Compare benchmark"},
      12:{1:"AI engineering checklist",4:"3 text models",5:"64 GB",6:"Ollama / CPU inference",7:"Installed host RAM",8:"Training and fine-tuning",9:"Pretrained models",10:"Processor",11:"Ryzen 7 7735HS",12:"Retrieval and media",13:"Local text / ViT / Whisper"},
      13:{1:"Measured tokens and end-to-end latency",4:"Workload",5:"Execution path",6:"Input tokens",7:"Output tokens",8:"Latency",9:"14 prompts",10:"Fixed",11:str(f["input_tokens"]),12:str(f["output_tokens"]),13:f"{f['mean_s']:.2f} s mean",14:"14 prompts",15:"Adaptive",16:str(a["input_tokens"]),17:str(a["output_tokens"]),18:f"{a['mean_s']:.2f} s mean",19:"Capital",20:"Qwen 0.5B",21:str(capital["input_tokens"]),22:str(capital["output_tokens"]),23:f"{capital['latency_ms']/1000:.2f} s",24:"Token totals include model review and revision. Latency uses the client clock."},
      14:{1:"Adaptive inference on a laptop",4:"Select a path.",5:"Check the answer.",6:"Stop within budget.",7:"NeuroRoute / SNH 2026"},
    }
    ns={"p":"http://schemas.openxmlformats.org/presentationml/2006/main","a":"http://schemas.openxmlformats.org/drawingml/2006/main"}
    target=ROOT/"NeuroRoute_SNH_Final_Editorial.pptx"
    with zipfile.ZipFile(source) as original,zipfile.ZipFile(target,"w",zipfile.ZIP_DEFLATED) as final:
        for item in original.infolist():
            data=original.read(item)
            match=re.fullmatch(r"ppt/slides/slide(\d+)\.xml",item.filename)
            if match:
                doc=etree.fromstring(data)
                shapes=doc.xpath(".//p:sp",namespaces=ns)
                for index,content in replacements[int(match[1])].items():
                    text=shapes[index].xpath(".//a:t",namespaces=ns)
                    text[0].text=content
                    for part in text[1:]:part.text=""
                data=etree.tostring(doc,encoding="UTF-8",xml_declaration=True,standalone=True)
            final.writestr(item,data)
    with zipfile.ZipFile(target) as final:
        assert final.testzip() is None and len(replacements)==14
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    main(parser.parse_args().source)
