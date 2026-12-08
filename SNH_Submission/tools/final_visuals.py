from boards import DEMO,EVIDENCE,read,page,table,clock
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def main():
    summary=read(EVIDENCE/"final/summary.json")
    metrics=[]
    for name in ["fixed","adaptive"]:
        d=summary[name]
        metrics.append((name.capitalize(),f'{d["mean_s"]:.2f} s',f'{d["median_s"]:.2f} s',f'{d["p95_s"]:.2f} s',f'{d["quality_rate"]:.1%}',d["output_tokens"]))
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11})
    fig,ax=plt.subplots(figsize=(9,4),layout="constrained",facecolor="#faf9f6")
    ax.set_facecolor("#faf9f6")
    for method,marker,color in [("fixed","s","#111111"),("adaptive","o","#e04f16")]:
        d=summary[method]
        ax.scatter(d["median_s"],100*d["quality_rate"],marker=marker,s=100,c=color,zorder=3)
        ax.annotate(f'{method.capitalize()}  {d["median_s"]:.2f} s / {d["quality_rate"]:.1%}',
            (d["median_s"],100*d["quality_rate"]),xytext=(12,-16 if method=="adaptive" else 10),
            textcoords="offset points",color=color,fontsize=12)
    ax.set(xlabel="Median client latency (seconds)",ylabel="Rubric coverage (%)",xlim=(2.4,3.8),ylim=(88,103))
    ax.grid(color="#dfdcd3",linewidth=.7)
    ax.spines[["top","right"]].set_visible(False)
    ax.set_title("Latency and rubric coverage",loc="left",fontweight="bold",fontsize=18)
    fig.savefig(EVIDENCE/"final/latency-quality.png",dpi=160)
    visuals=DEMO/"visuals.html"
    base=visuals.read_text(encoding="utf-8")
    base=base[:base.index('<section id="title">')]
    def section(key,label,title,body):
        return page(key,label,title,body)
    sections=[
        section("intro","SNH 2026","NeuroRoute<span>.</span>","<p class='lead'>Self-Optimizing AI Inference Architecture</p><div class='rule'></div><p>Mission Console · CPU demonstration</p>"),
        section("problem","Challenge","Every request has a different cost",table(["Input","Required decision"],[("Factual question","Model capacity and stopping point"),("Calculation","Tool selection and exact verification"),("Document question","Retrieve a passage and confirm grounding"),("Complex design","Reasoning model and response review")])),
        section("architecture","Architecture","Adaptive execution in bounded rounds","<img src='final-architecture.svg' alt='Adaptive execution architecture'><p>A failed check can schedule another acyclic round while the request has budget.</p>"),
        section("bench","14 paired prompts","Fixed versus adaptive inference",table(["Path","Mean","Median","P95","Rubric coverage","Output tokens"],metrics)+"<p>13 of 14 successful tasks on each path. Local monetary cost unavailable.</p><img style='max-height:29vh' src='../evidence/final/latency-quality.png' alt='Latency and rubric coverage chart'>"),
        section("conclusion","Feasibility","A trace for every decision","<div class='next'><h2>CPU execution</h2><p>Ryzen 7 7735HS, local Ollama and three model profiles.</p></div><div class='next'><h2>Practical limits</h2><p>Small paired evaluation, heuristic confidence, and bounded retrieval collection.</p></div>")]
    (DEMO/"final-visuals.html").write_text(base+"".join(sections)+"<footer><span>NeuroRoute Mission Console</span><span>Final submission</span></footer></div></html>",encoding="utf-8")
    cues=read(DEMO/"final-cues.json")
    rows=["# Final demo narration","","Paste one paragraph at a time into ElevenLabs Text to Speech using the same English voice and model. Generate each clip and download it as WAV. Place each clip at its listed start time and use speech pacing or trailing silence to fit its interval. The shipped video uses Microsoft Zira Desktop.","","[ElevenLabs Text to Speech guide](https://elevenlabs.io/docs/eleven-creative/playground/text-to-speech)"]
    timestamp=0
    for _,title,key,duration,text in cues:
        rows+=["",f"## {clock(timestamp)}–{clock(timestamp+duration)} · {title} / {key}","",text]
        timestamp+=duration
    (DEMO/"Final-Narration.md").write_text("\n".join(rows)+"\n",encoding="utf-8")
if __name__=="__main__":main()
