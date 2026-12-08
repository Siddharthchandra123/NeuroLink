# Final demo narration

Paste one paragraph at a time into ElevenLabs Text to Speech using the same English voice and model. Generate each clip and download it as WAV. Place each clip at its listed start time and use speech pacing or trailing silence to fit its interval. The shipped video uses Microsoft Zira Desktop.

[ElevenLabs Text to Speech guide](https://elevenlabs.io/docs/eleven-creative/playground/text-to-speech)

## 00:00–00:20 · Introduction / intro

Every AI request is different. So why should every request use the same model? Introducing NeuroRoute. This CPU demonstration follows each request from its first assessment to an answer, a revision, or a documented stop.

## 00:20–00:45 · Challenge / problem

A fixed pipeline sends every job down the same path. A factual question needs a short answer. A calculation needs a tool that can give an exact result. A document question needs evidence. The challenge asks the system to choose these steps, size its budget, and decide when to stop.

## 00:45–01:15 · Architecture / architecture

Fast API assesses task type, reasoning depth, risk, and input modality. The planner builds a directed acyclic graph from the required capabilities. Execution can include a local tool, an installed model, or a verification pass. When a check fails, the controller can create another graph with its own execution record. Both rounds draw from the same budget.

## 01:15–01:28 · Model routing / capital

Start with the capital of India. The console selects the half-billion-parameter Qwen model and shows the answer, elapsed time, and token counts.

## 01:28–01:41 · Model routing / code

A Python function takes a different route. The installed Qwen Coder model produces the answer. A second model can review the response against the request.

## 01:41–01:55 · Model routing / design

The distributed payment design goes directly to seven-billion-parameter Qwen. The trace records the answer and the independent review pass, along with their execution times.

## 01:55–02:12 · Retrieval and tools / interest

For compound interest, the graph adds a restricted calculator. It computes twenty-three thousand four hundred sixty-six point four currency units. The verifier checks the generated answer against that exact result.

## 02:12–02:30 · Retrieval and tools / knowledge

This question asks about the local runtime guide. NeuroRoute retrieves the relevant passage, gives it to the model, and checks the returned quotation and source identifier. The answer cites the passage that supports it.

## 02:30–03:00 · Confidence / escalation

An archive question makes the confidence loop visible. The trace shows the initial model, the checks that passed or failed, and any revision. In the benchmark, the first answer failed the grounding check. The seven-billion-parameter model retried, supplied the source, and passed. Confidence here is the fraction of applicable checks passed.

## 03:00–03:15 · Confidence / fallback

Provider fallback is a separate mechanism. In this recorded test, a loopback endpoint returned a deliberate five oh three. The normal fallback logic then called the real Ollama backup and received an answer.

## 03:15–03:40 · Budget / limit

Set the maximum number of model calls to zero and execute a factual prompt. Assessment can still run, but the reasoner stops before making an inference call. The trace shows the allocated and consumed budget, and the termination reason. A partially completed request can still return its best available answer.

## 03:40–04:15 · Benchmark / bench

The comparison uses fourteen prompts per path across seven workload types. Adaptive routing covered every prespecified rubric item. Fixed routing missed one item. Both completed thirteen tasks under their respective success rules. Adaptive median latency was lower, while mean latency and token use were higher. Each path ran once per prompt. See the raw files for model residency, per-task trade-offs, and the failed verification.

## 04:15–04:29 · Conclusion / vision

An uploaded image adds a real vision node. A local image classifier identifies a cat. The console shows the model output together with the answer.

## 04:29–04:45 · Conclusion / conclusion

NeuroRoute runs locally on a Windows laptop. The submission includes the source, measured results, and execution traces so you can inspect each decision.
