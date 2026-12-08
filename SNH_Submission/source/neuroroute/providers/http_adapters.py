"""Real HTTP adapters. No provider SDK is required; all calls use httpx."""
import time
import httpx
from .base import GenerationResult, ProviderError, ProviderAdapter


class OpenAICompatibleAdapter(ProviderAdapter):
    def __init__(self, provider_name: str):
        self.provider_name = provider_name

    async def generate(self, *, model, prompt, api_key, base_url, timeout, max_tokens=None, deterministic=False):
        if not base_url:
            if self.provider_name == "openai":
                base_url = "https://api.openai.com/v1"
            elif self.provider_name == "ollama":
                base_url = "http://127.0.0.1:11434/v1"
            else:
                raise ProviderError(f"{self.provider_name} requires a configured base URL")
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                payload = {"model": model, "messages":[{"role":"user","content":prompt}]}
                if max_tokens is not None:
                    payload["max_tokens"] = max_tokens
                if deterministic:
                    payload.update(temperature=0, seed=7)
                response = await client.post(base_url.rstrip("/") + "/chat/completions", headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
            text = data["choices"][0]["message"]["content"]
            usage = data.get("usage") or {}
            actual_model = (data.get("model") or model) if max_tokens is not None else model
            result = GenerationResult(self.provider_name, actual_model, text,
                usage.get("prompt_tokens"), usage.get("completion_tokens"),
                (time.perf_counter()-started)*1000)
            if max_tokens is not None:
                result.finish_reason = data["choices"][0].get("finish_reason")
            return result
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text[:1000]
            raise ProviderError(
                f"{self.provider_name} HTTP {exc.response.status_code}: {detail}"
            ) from exc

        except httpx.RequestError as exc:
            raise ProviderError(
                f"{self.provider_name} connection error: {type(exc).__name__}: {exc}"
            ) from exc

        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError(
                f"{self.provider_name} response parsing error: "
                f"{type(exc).__name__}: {exc}"
            ) from exc


class AnthropicAdapter(ProviderAdapter):
    async def generate(self, *, model, prompt, api_key, base_url, timeout):
        if not api_key:
            raise ProviderError("ANTHROPIC_API_KEY is not configured")
        base_url = (base_url or "https://api.anthropic.com").rstrip("/")
        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(base_url + "/v1/messages",
                    headers={"x-api-key":api_key, "anthropic-version":"2023-06-01",
                             "content-type":"application/json"},
                    json={"model":model,"max_tokens":1024,
                          "messages":[{"role":"user","content":prompt}]})
                response.raise_for_status()
                data = response.json()
            text = "".join(x.get("text","") for x in data.get("content",[]) if x.get("type")=="text")
            usage = data.get("usage") or {}
            return GenerationResult("anthropic", model, text, usage.get("input_tokens"),
                usage.get("output_tokens"), (time.perf_counter()-started)*1000)
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            raise ProviderError(f"anthropic request failed: {exc}") from exc


class GeminiAdapter(ProviderAdapter):
    async def generate(self, *, model, prompt, api_key, base_url, timeout):
        if not api_key:
            raise ProviderError("GEMINI_API_KEY is not configured")
        base_url = (base_url or "https://generativelanguage.googleapis.com").rstrip("/")
        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{base_url}/v1beta/models/{model}:generateContent",
                    params={"key":api_key},
                    json={"contents":[{"parts":[{"text":prompt}]}]})
                response.raise_for_status()
                data = response.json()
            text = "".join(p.get("text","") for p in
                data.get("candidates",[{}])[0].get("content",{}).get("parts",[]))
            usage = data.get("usageMetadata") or {}
            return GenerationResult("gemini", model, text,
                usage.get("promptTokenCount"), usage.get("candidatesTokenCount"),
                (time.perf_counter()-started)*1000)
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError(f"gemini request failed: {exc}") from exc


def adapter_for(provider: str) -> ProviderAdapter:
    if provider == "anthropic":
        return AnthropicAdapter()
    if provider == "gemini":
        return GeminiAdapter()
    if provider in {"openai", "ollama", "muse"}:
        return OpenAICompatibleAdapter(provider)
    raise ProviderError(f"Unsupported provider: {provider}")
