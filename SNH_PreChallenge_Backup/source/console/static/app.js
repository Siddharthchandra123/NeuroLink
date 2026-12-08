const $ = id => document.getElementById(id);
const prompts = [
  "What is artificial intelligence? Explain in three sentences.",
  "Design a fault-tolerant distributed payment processing system with idempotency, retry policies and failure recovery.",
  "Implement a thread-safe LRU cache in Python and explain its time and space complexity."
];
const human = value => String(value ?? "Unavailable").replaceAll("_", " ");
const seconds = ms => ms == null ? "Unavailable" : (ms / 1000).toFixed(2) + " s";
function el(tag, value, cls) {
  const item = document.createElement(tag);
  if (value != null) item.textContent = value;
  if (cls) item.className = cls;
  return item;
}
function metric(name, value) {
  const row = el("div", null, "metric");
  row.append(el("span", name), el("strong", human(value)));
  return row;
}
function stats(pairs) {
  const grid = el("div", null, "grid");
  for (const [name, value] of pairs) {
    const cell = el("div", null, "stat");
    cell.append(el("small", name), el("strong", human(value)));
    grid.append(cell);
  }
  return grid;
}
function table(headers, rows) {
  const t = el("table");
  const head = t.createTHead().insertRow();
  headers.forEach(name => head.append(el("th", name)));
  const body = t.createTBody();
  rows.forEach(row => {const tr = body.insertRow(); row.forEach(v => tr.append(el("td", human(v))));});
  return t;
}
async function api(path, data) {
  const response = await fetch("/api/" + path, data ? {
    method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)
  } : {});
  if (!response.ok) throw Error("API returned " + response.status + " for " + path);
  return response.json();
}
async function refresh() {
  try {
    const [h, p, t] = await Promise.all([api("health"), api("v3/providers/status"), api("v3/telemetry/recent")]);
    $("health").textContent = h.status === "ok" ? "Backend online" : h.status;
    $("health").className = "status" + (h.status === "ok" ? " good" : "");
    $("version").textContent = "v" + h.version;
    $("providers").replaceChildren(table(["Provider","Enabled","Configured","Latest observed attempt"],
      p.providers.map(x => [x.provider, x.enabled ? "Yes":"No", x.configured ? "Yes":"No",
        t.events.filter(event => event.model_id === x.model_id).at(-1)?.status ?? "Unavailable"])));
  } catch (error) {
    $("health").className = "status"; $("health").textContent = "Status unavailable";
    $("providers").textContent = error.message;
  }
}
function render(data, elapsed) {
  const a = data.plan.assessment, g = data.generation;
  $("profile").replaceChildren(metric("Complexity", a.complexity + " · " + a.complexity_score + "/100"),
    metric("Risk", a.risk), metric("Intent",data.recommendation.intent),
    metric("Required capabilities", data.plan.nodes.map(n => human(n.component)).join(" · ")));
  $("results").hidden = false;
  $("state").textContent = human(data.status ?? "preview");
  $("state").className = "status" + (data.status === "completed" ? " good":"");
  $("response").replaceChildren(stats([["Provider",g?.provider],["Model",g?.model],["End to end",seconds(elapsed)],
    ["Input tokens",g?.input_tokens],["Output tokens",g?.output_tokens]]));
  const message = data.execution?.results.find(n => n.status === "failed")?.error;
  $("response").append(el("div",g?.text ?? (data.status === "approval_required" ? "Approval required for this request." : message ?? "No generated response for this record."),"answer"));
  $("route").replaceChildren(el("h3","Inference candidates"),table(["Rank","Provider","Model","Fit score"],
    data.candidates.map((c,i) => [i+1,c.provider,c.model,c.score + "/100"])),
    el("p","Eligible models are ordered by cost and latency preference after modality, complexity and configuration checks."),
    el("h3","Planner recommendation"),el("p",data.recommendation.rationale.join(" ")),
    el("p",a.rationale.join(" ")));
  const graph = el("div",null,"graph");
  for (const node of data.plan.nodes) {
    const actual = data.execution?.results.find(n => n.node_id === node.id);
    const box = el("div",null,"node");
    box.append(el("strong",human(node.component)),el("small",human(actual?.status ?? "planned")));
    if(node.depends_on.length) graph.append(el("span","→"));
    graph.append(box);
  }
  $("trace").replaceChildren(el("h3","Execution graph"),graph,
    el("p","Request " + data.plan.request_id),stats([["Backend",seconds(data.duration_ms)],["Provider",seconds(g?.latency_ms)],
      ["Fallbacks",g?.fallback_count ?? (data.attempts?.length ? data.attempts.length-1 : undefined)]]),
    el("h3","Provider attempts"));
  if(data.attempts?.length) $("trace").append(table(["Order","Provider","Model ID","Outcome","Duration"],data.attempts.map((x,i)=>[i+1,x.provider,x.model_id,x.status,seconds(x.latency_ms)])));
  else $("trace").append(el("p","No provider attempts recorded."));
}
function tab(name) {
  for (const b of document.querySelectorAll("[data-tab]")) {
    $(b.dataset.tab).hidden = b.dataset.tab !== name;
    b.setAttribute("aria-pressed",String(b.dataset.tab === name));
  }
}
function reset() {
  $("results").hidden = true; $("feedback").textContent = "";
  $("profile").replaceChildren(el("p","Preview or execute a request to see its assessment."));
}
async function submit(execute) {
  const prompt = $("prompt").value.trim();
  if (!prompt) { $("feedback").textContent = "Enter a prompt to continue."; return; }
  const buttons = [...document.querySelectorAll(".prompt button"), $("prompt")];
  buttons.forEach(b=>b.disabled=true);
  reset();
  try {
    const req = {prompt,request_id:crypto.randomUUID()};
    $("feedback").textContent = "Assessing request…";
    const plan = await api("mission/preview",req);
    render(plan); tab("route");
    if(execute) {
      $("feedback").textContent = "Executing route · waiting for backend…";
      const start = performance.now();
      const result = await api("mission/execute",req);
      render(result,performance.now()-start); tab("response");
    }
    $("feedback").textContent = "";
  } catch(error) { $("feedback").textContent = error.message; }
  finally { buttons.forEach(b=>b.disabled=false); refresh(); }
}
$("form").onsubmit = event => {event.preventDefault(); submit(true);};
$("preview").onclick = () => submit(false);
$("prompt").oninput = reset;
for(const b of document.querySelectorAll("[data-preset]")) b.onclick=()=>{$("prompt").value=prompts[Number(b.dataset.preset)];reset();};
for(const b of document.querySelectorAll("[data-tab]")) b.onclick=()=>tab(b.dataset.tab);
for(const id of ["runtime","workspace"]) $(id).onclick=()=>{
  $("system").hidden=id!=="runtime"; $("work").hidden=id!=="workspace";
  for(const other of ["runtime","workspace"]) $(other).setAttribute("aria-pressed",String(id===other));
  if(id==="runtime") refresh();
};
$("refresh").onclick=refresh;
refresh();
