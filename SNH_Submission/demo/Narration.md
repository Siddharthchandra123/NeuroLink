# NeuroRoute demonstration narration

The timestamps refer to the final edit. The voice in the MP4 is Microsoft Zira Desktop, synthesized locally. Each section can also be pasted into ElevenLabs.

## 00:00–00:20 · Introduction

Every AI request is different. So why should every request use the same model? Introducing NeuroRoute. Intelligence, intelligently routed.

This is the Mission Console, running locally on a Windows laptop.

## 00:20–00:50 · Static selection

Consider these three jobs. The first asks for three sentences. The second needs a payment architecture. The third asks for working Python. A fixed endpoint accepts all three, but the endpoint alone tells us very little about the work behind each answer.

Here is the actual runtime. Ollama is configured. The other providers are disabled for this demonstration. The last observed attempt gives us evidence about a call that really happened.

## 00:50–01:25 · Architecture

Follow a request from left to right. The browser calls Fast API. The planner assesses the prompt and builds a dependency graph. The reasoner asks the model registry for eligible candidates. The winning adapter sends the prompt to Ollama. The response carries the model name, token counts, timing, and attempt history back to the console.

Two decisions are visible here. The planner recommends a capability profile. Separately, the runtime ranks models that are enabled and configured. With this local configuration, the eligible candidate is Qwen two point five, seven billion parameters.

## 01:25–02:25 · Request complexity

Let's preview the first benchmark prompt. Explaining artificial intelligence in three sentences scores ten out of a hundred. The risk is low, the intent is explanation, and the graph requires a single reasoner.

Now select system design. The request mentions distributed payments, retries, and recovery. The word design triggers the multi-step rule. The score rises to twenty-eight, still within the low band of the current heuristic.

The cache implementation also scores twenty-eight, with implementation as its intent. These prompts show exactly where the classifier draws its boundaries. The benchmark records the scores it returned.

For comparison, this additional preview explicitly asks for distributed database architecture and security checks. Multiple technical signals move it into the medium band. The risk rule adds a verifier to the plan. This is a preview, so neither node has run.

## 02:25–03:25 · Real inference

Back to the three-sentence question. I select Analyse and Execute. The console obtains a plan and sends the request to the running backend. The inference wait is edited here. The recorded timing remains visible.

Here is the answer returned by the local model during this recording. The provider and model fields identify the endpoint that answered. The token counts come from the provider's response, and end-to-end time comes from the browser.

Each run can produce different wording and a different number of tokens. That's why the submission preserves the complete response for every measured prompt. You can inspect what the model actually produced alongside how long it took, including the code and the design explanation.

These are the three sequential benchmark runs. The payment design produced the longest answer and took the longest. The benchmark timer includes the full request to the backend.

## 03:25–04:10 · Execution and fallback

Open the execution trace for the answer we just saw. The reasoner node completed. Below it, the request identifier ties this record to its timings and provider attempt. The normal run shows a single successful call. Its fallback count is zero.

Now look at a separate, controlled fallback test. In an isolated registry, the first endpoint deliberately returned HTTP five oh three. The real fallback loop then called Ollama, which returned the text shown here. Both attempts and their elapsed times are captured. The primary failure was introduced for this test. The normal service kept its original configuration.

## 04:10–04:40 · Impact and roadmap

We also sent the same three prompts directly to the same model. The table preserves both sets of timings and output lengths. Each cell represents a single run. Model warm-up and different answer lengths affect the comparison, so these measurements support inspection of individual runs.

Today, NeuroRoute makes a model decision inspectable from prompt to response. Next come calibrated routing, broader evaluation, and integration with MUSE Nova and AMD AI Factory.

## Optional ElevenLabs voice track

Sign in to ElevenLabs and open Text to Speech. Select an English voice and keep the same voice and model throughout. Paste one section above, omitting its heading, and choose Generate speech. In History, use the download icon and select WAV. Repeat for all seven sections. Place each clip at its listed start time in your editor and adjust pauses to reach the next cut. Keep the displayed inference measurements intact. [ElevenLabs Text to Speech guide](https://elevenlabs.io/docs/eleven-creative/playground/text-to-speech)