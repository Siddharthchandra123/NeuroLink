(async function () {
  let catalog;
  try { catalog=await api("v4/registry"); } catch (_) {return;}
  const controls=el("details");
  controls.id="limits";controls.append(el("summary","Execution settings and attachments"));
  function field(labelText,input) {
    const label=el("label",labelText);label.htmlFor=input.id;controls.append(label,input);return input;
  }
  const cap=el("input");cap.id="callcap";cap.type="number";cap.min=0;cap.max=8;cap.placeholder="Automatic";
  field("Maximum model calls",cap);
  const keys=el("input");keys.id="fields";keys.placeholder="Optional comma-separated fields";field("Required JSON keys",keys);
  const media=el("input");media.id="media";media.type="file";media.accept=".png,.jpg,.jpeg,.wav";field("Image or English PCM WAV",media);
  $("form").insertBefore(controls,$("form").querySelector(".actions"));
  const examples=[
    ["Capital","What is the capital of India?"],["Interest","Calculate compound interest on ₹50,000 at 8% annually for five years."],
    ["Knowledge","According to the runtime guide, what is the telemetry retention window?"],
    ["Design","Design a fault-tolerant distributed payment processing architecture with idempotency, retry policies and recovery. Give three brief points."],
    ["Code","Write a Python function is_even(n) that returns a Boolean. Only show the function."],
    ["Structured output","Extract the instrument and reading from this report as JSON. The barometer recorded 1013 hectopascals."]];
  const presets=document.querySelector(".presets");presets.replaceChildren();
  for(const [label,prompt] of examples) {
    const b=el("button",label);b.onclick=()=>{$("prompt").value=prompt;keys.value=label==="Structured output"?"instrument,reading":"";reset();};
    presets.append(b);
  }
  const bench=el("section",null,"panel");bench.id="benchmark-panel";$("system").append(bench);
  const proof=el("section",null,"panel");proof.id="fallback-panel";$("system").append(proof);
  const models=el("section",null,"panel");models.id="adaptive-models";$("system").insertBefore(models,bench);
  models.append(el("h2","Installed adaptive models"),table(["Model","Task categories","Relative compute","Context cap"],
    catalog.models.map(m=>[m.model_name,m.tasks.join(", "),m.cost_tier,m.context_limit])));
  $("runtime").addEventListener("click",async()=>{
    try {
      const b=await api("v4/benchmark");
      bench.replaceChildren(el("h2","Fixed versus adaptive"),table(["Path","Requests","Mean","Median","P95","Rubric coverage","Output tokens"],
        ["fixed","adaptive"].map(k=>[k,b[k].n,b[k].mean_s.toFixed(2)+" s",b[k].median_s.toFixed(2)+" s",b[k].p95_s.toFixed(2)+" s",(100*b[k].quality_rate).toFixed(1)+"%",b[k].output_tokens])),
        el("p","Mean latency change: "+(-b.latency_change_pct).toFixed(1)+"% compared with fixed. One paired trial per prompt. Dollar cost is unavailable."));
    } catch(_){bench.replaceChildren(el("p","Completed benchmark unavailable."));}
    try {const f=await api("v4/examples");proof.replaceChildren(el("h2","Recorded provider fallback"),el("p",f.setup),
      table(["Attempt","Endpoint","Outcome","Latency"],f.attempts.map((a,i)=>[i+1,a.model_id,a.status,seconds(a.latency_ms)])),el("p",f.generation.text));}catch(_){}
  });
  async function payload() {
    const data={prompt:$("prompt").value.trim(),required_keys:keys.value.split(",").map(k=>k.trim()).filter(Boolean)};
    if(!data.prompt)throw Error("Enter a prompt.");
    if(cap.value!=="")data.budget={model_calls:Number(cap.value)};
    const f=media.files[0];
    if(f){
      if(f.size>2000000)throw Error("Attachment exceeds 2 MB.");
      data.attachments=[{filename:f.name,media_type:f.name.toLowerCase().endsWith(".wav")?"audio/wav":f.type,size_bytes:f.size}];
      data.media_base64=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result.split(",")[1]);r.onerror=reject;r.readAsDataURL(f);});
    }
    return data;
  }
  function profile(a){
    $("profile").replaceChildren(metric("Task",a.category),metric("Complexity",a.complexity+" · "+a.complexity_score+"/100"),metric("Risk",a.risk),
      metric("Capabilities",[a.requires_tool?"calculator":null,a.requires_retrieval?"retrieval":null,...a.modalities,a.requires_review?"review":null].filter(Boolean).join(" · ")),
      metric("Model call budget",a.budget.model_calls));
  }
  function nodes(list,results=[]){
    const g=el("div",null,"graph");
    for(const node of list){
      if(node.depends_on.length)g.append(el("span","→"));
      const box=el("div",null,"node");box.append(el("strong",human(node.component)),
        el("small",node.config.model || node.config.tool || node.config.mode || ""),
        el("small",results.find(r=>r.node_id===node.id)?.status ?? "planned"));g.append(box);
    }return g;
  }
  async function run(execute){
    if($("execute").disabled)return;
    const buttons=[...document.querySelectorAll(".prompt button, .prompt input, .prompt textarea")];
    try {
      const req=await payload();reset();buttons.forEach(b=>b.disabled=true);
      $("feedback").textContent="Assessing request…";
      const p=await api("v4/preview",req);profile(p.assessment);
      $("results").hidden=false;$("state").textContent="Preview";
      $("route").replaceChildren(el("h3","Generated pathway"),nodes(p.nodes),el("h3","Model ranking"),
        table(["Model","Task fit","Relative compute"],p.candidates.map(m=>[m.model_name,m.tasks.join(", "),m.cost_tier])),
        el("p",Object.entries(p.assessment.factors).filter(([,v])=>v).map(([k,v])=>human(k)+" +"+v).join(" · ")));
      $("response").textContent="Preview only";$("trace").textContent="Awaiting execution";tab("route");
      if(!execute){$("feedback").textContent="";return;}
      $("feedback").textContent="Executing the generated pathway…";
      const r=await api("v4/execute",req);const b=r.budget;const a=r.answer;
      $("state").textContent=human(r.termination);$("state").className="status"+(r.termination==="accepted"?" good":"");
      $("response").replaceChildren(stats([["Model",a?.model],["Provider",a?.provider],["Latency",seconds(r.duration_ms)],["Input / output tokens",b.reported_input_tokens+" / "+b.reported_output_tokens],
        ["Confidence",a?.confidence?.score],["Model calls",b.consumed.model_calls]]),el("div",a?.text || "No answer was generated.","answer"));
      const tr=$("trace");tr.replaceChildren(el("h3","Execution rounds"));
      for(const round of r.rounds){
        tr.append(el("h4",human(round.cause)),el("p",round.graph_id),nodes(round.nodes,round.results),
          el("p","Confidence "+(round.confidence?.score??"unavailable")+" · "+(round.confidence?.deficiencies.join(", ")||"No recorded deficiencies")),
          table(["Node","Started (UTC)","Duration"],round.events.map(e=>[e.component,e.at.slice(11,23),seconds(e.duration_ms)])));
        if(round.confidence)tr.append(table(["Confidence factor","Outcome"],Object.entries(round.confidence.factors).map(([key,val])=>[key,val?"Passed":"Failed"])));
      }
      tr.append(el("h3","Resource budget"),table(["Resource","Allocated","Consumed","Remaining"],Object.keys(b.allocated).map(k=>[k,b.allocated[k],typeof b.consumed[k]==="number"?+b.consumed[k].toFixed(2):null,typeof b.remaining[k]==="number"?+b.remaining[k].toFixed(2):null])),
        el("h3","Provider attempts"),table(["Role","Model","Status","Duration"],r.attempts.map(x=>[x.role,x.model,x.cause||x.status,seconds(x.duration_ms)])));
      if(r.tool)$("response").append(el("p","Calculator · "+r.tool.value+" "+(r.tool.unit||"")));
      if(r.retrieval)$("response").append(el("p","Retrieved sources · "+r.retrieval.map(h=>h.source).join(", ")));
      if(r.media)$("response").append(el("p","Perception · "+JSON.stringify(r.media)));
      $("feedback").textContent="";tab("response");
    }catch(err){$("feedback").textContent=err.message;}
    finally{buttons.forEach(b=>b.disabled=false);}
  }
  $("form").onsubmit=e=>{e.preventDefault();run(true);};$("preview").onclick=()=>run(false);
  document.querySelector(".docs").href="http://127.0.0.1:8011/docs";
  document.documentElement.dataset.adaptive="ready";
})();
