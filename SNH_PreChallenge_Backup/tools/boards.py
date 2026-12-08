"""Build local presentation visuals from saved responses."""
from html import escape
from itertools import groupby
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo"
EVIDENCE = ROOT / "evidence"
def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def table(headers, rows):
    cells = lambda tag, row: "".join(f"<{tag}>{escape(str(v))}</{tag}>" for v in row)
    return "<table><thead><tr>"+cells("th",headers)+"</tr></thead><tbody>"+ "".join("<tr>"+cells("td",r)+"</tr>" for r in rows)+"</tbody></table>"

def page(anchor, eyebrow, title, content):
    return f'<section id="{anchor}"><label>{eyebrow}</label><h1>{title}</h1>{content}</section>'

def clock(seconds):
    return f"{seconds//60:02}:{seconds%60:02}"

def main():
    rows = read(EVIDENCE/"benchmarks.json")
    static = {r["scenario"]:r for r in read(EVIDENCE/"static-baseline.json")}
    fallback=read(EVIDENCE/"fallback.json")
    names={"simple":"Three-sentence explanation","reasoning":"Distributed payment design","coding":"Thread-safe LRU cache"}
    cover=page("title","SNH · Product demonstration","NeuroRoute<span>.</span>",
        '<p class="lead">Intelligence, intelligently routed.</p><div class="rule"></div><p>Mission Console &nbsp; / &nbsp; Local inference with Qwen 2.5</p>')
    workloads=page("workloads","Benchmark workload","Three requests. One local model.",
        table(["Task","Assessment","Score","Output tokens"],[(names[r["scenario"]],r["complexity"].title(),f'{r["complexity_score"]}/100',r["output_tokens"]) for r in rows])+
        "<p>Recorded with Ollama · Qwen 2.5 7B · balanced routing preferences</p>")
    architecture=page("architecture","System architecture","From prompt to provider.",'<img alt="Architecture diagram" src="architecture.svg">')
    measures=page("measures","Measured execution","What the backend returned.",
        table(["Workload","Input tokens","Output tokens","End to end"],[(names[r["scenario"]],r["input_tokens"],r["output_tokens"],f'{r["end_to_end_ms"]/1000:.2f} s') for r in rows])+
        "<p>One HTTP round trip per scenario. Complete responses are preserved in the evidence directory.</p>")
    proof=page("fallback","Isolated fallback test","Recovery after HTTP 503.",
        table(["Attempt","Endpoint","Outcome","Adapter time"],[(i+1,a["model_id"].replace("_"," "),a["status"],f'{a["latency_ms"]/1000:.2f} s') for i,a in enumerate(fallback["attempts"])])+
        "<blockquote>"+escape(fallback["generation"]["text"])+"</blockquote><p>Controlled primary · real Ollama backup · source: evidence/fallback.json</p>")
    comparison=page("comparison","Same prompts · same model","Direct and routed inference.",
        table(["Workload","Routed time","Direct time","Output tokens · routed / direct"],[
        (names[r["scenario"]],f'{r["end_to_end_ms"]/1000:.2f} s',f'{static[r["scenario"]]["latency_ms"]/1000:.2f} s',
        f'{r["output_tokens"]} / {static[r["scenario"]]["usage"]["completion_tokens"]}') for r in rows])+
        "<p>One sample per path. Sequential runs with variable output lengths and warm-up conditions.</p>")
    roadmap=page("roadmap","Next steps","Beyond the local runtime.",
        "<div class='next'><h2>Routing quality</h2><p>Calibrate the heuristic against labeled requests and evaluate answer quality across models.</p></div><div class='next'><h2>Provider integrations</h2><p>Connect and verify MUSE Nova and AMD AI Factory with real workloads.</p></div>")
    style="""*{box-sizing:border-box}body{background:#faf9f6;color:#111;font:22px/1.45 'Segoe UI',Arial,sans-serif;margin:0}.wrap{max-width:1310px;margin:auto;padding:0 4vw}header,footer{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #111;height:76px}header b{font:600 23px 'Segoe UI';letter-spacing:-1px}header b:before{content:'↗';background:#e04f16;color:#fff;padding:0 6px;margin-right:10px}header small,footer,label{font:14px Consolas,monospace;letter-spacing:.06em}section{display:none;min-height:69vh;padding:8vh 0 3vh}section:target{display:block}label,h1 span{color:#ae3c11}label{text-transform:uppercase}h1{font:normal clamp(52px,5vw,86px)/1.08 Georgia,serif;letter-spacing:-.05em;margin:18px 0 34px}#title h1{font-size:clamp(90px,10vw,170px);margin:22px 0 2px}.lead{font:normal 36px Georgia,serif;color:#45453e}.rule{width:66px;height:4px;background:#e04f16;margin:42px 0 16px}p{color:#55564f}table{width:100%;border-collapse:collapse;text-align:left}td,th{padding:16px 10px;border-bottom:1px solid #d2d1c9}th{font:14px Consolas,monospace;text-transform:uppercase;color:#55564f}td:first-child{font-weight:600}blockquote{margin:26px 0;padding:5px 20px;border-left:4px solid #e04f16;font:normal 27px/1.4 Georgia,serif}img{width:100%;max-height:44vh}footer{border:0;border-top:1px solid #c6c4b9;height:52px;color:#62635a}.next{display:grid;grid-template-columns:1fr 2fr;align-items:baseline;gap:32px;border-top:1px solid #c6c4b9}.next h2{font:normal 32px Georgia,serif}"""
    html="<!doctype html><html lang='en'><meta charset='utf-8'><title>NeuroRoute · Demonstration</title><style>"+style+"</style><div class='wrap'><header><b>NeuroRoute</b><small>SNH / 2026</small></header>"+cover+workloads+architecture+measures+proof+comparison+roadmap+"<footer><span>NeuroRoute Mission Console</span><span>Submission demonstration</span></footer></div></html>"
    (DEMO/"visuals.html").write_text(html,encoding="utf-8")
    lines=["# NeuroRoute demonstration narration","", "The timestamps refer to the final edit. The voice in the MP4 is Microsoft Zira Desktop, synthesized locally. Each section can also be pasted into ElevenLabs.",""]
    elapsed=0
    for chapter, items in groupby(read(DEMO/"cues.json"),key=lambda cue:cue[0]):
        items=list(items)
        stop=elapsed+sum(cue[3] for cue in items)
        lines.extend([f"## {clock(elapsed)}–{clock(stop)} · {items[0][1]}",""])
        lines.extend([cue[4]+"\n" for cue in items])
        elapsed=stop
    lines += ["## Optional ElevenLabs voice track","",
        "Sign in to ElevenLabs and open Text to Speech. Select an English voice and keep the same voice and model throughout. Paste one section above, omitting its heading, and choose Generate speech. In History, use the download icon and select WAV. Repeat for all seven sections. Place each clip at its listed start time in your editor and adjust pauses to reach the next cut. Keep the displayed inference measurements intact. [ElevenLabs Text to Speech guide](https://elevenlabs.io/docs/eleven-creative/playground/text-to-speech)"]
    (DEMO/"Narration.md").write_text("\n".join(lines),encoding="utf-8")

if __name__=="__main__":
    main()
