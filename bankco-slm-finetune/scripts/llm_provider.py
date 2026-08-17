"""Thin, unified structured-output client across OpenAI / Anthropic / Gemini.

Each provider gets structured JSON out of an LLM differently — OpenAI has a
native Structured Outputs mode, Anthropic gets there via forced tool-use,
Gemini via response_schema — but callers here just get one interface:
`await client.parse(model, prompt, SomePydanticModel)` -> that model instance
(or None if the call produced nothing parseable).
"""

import asyncio
import io
import json
import time
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

PROVIDERS = ("openai", "anthropic", "gemini")

# Curated, not exhaustive — chosen for a cheap/fast "generation" model and a
# stronger "judge" model per provider.
DEFAULT_MODELS: dict[str, dict[str, str]] = {
    "openai": {"gen": "gpt-5.6-luna", "judge": "gpt-5.6-luna"},
    "anthropic": {"gen": "claude-haiku-4-5", "judge": "claude-sonnet-5"},
    "gemini": {"gen": "gemini-3.5-flash-lite", "judge": "gemini-3.5-flash"},
}

MODELS_BY_PROVIDER: dict[str, list[str]] = {
    "openai": ["gpt-5.6-luna", "gpt-5.6-terra", "gpt-5.6-sol", "gpt-5.5", "gpt-5.4-mini", "gpt-5.4", "gpt-5-nano", "gpt-5-mini"],
    "anthropic": ["claude-haiku-4-5", "claude-sonnet-5", "claude-opus-5", "claude-fable-5"],
    "gemini": ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.1-pro-preview"],
}


class LLMClient:
    def __init__(self, provider: str, api_key: str):
        if provider not in PROVIDERS:
            raise ValueError(f"unknown provider: {provider!r}, expected one of {PROVIDERS}")
        self.provider = provider
        self.api_key = api_key

        if provider == "openai":
            from openai import AsyncOpenAI

            self._client = AsyncOpenAI(api_key=api_key)
        elif provider == "anthropic":
            from anthropic import AsyncAnthropic

            self._client = AsyncAnthropic(api_key=api_key)
        else:  # gemini
            from google import genai

            self._client = genai.Client(api_key=api_key)

    def _is_rate_limit(self, exc: BaseException) -> bool:
        """True if *exc* is a provider-side rate-limit / quota error."""
        s = str(exc).lower()
        return any(key in s for key in ("rate limit", "rate_limit", "429", "resource_exhausted", "resource has been exhausted"))

    async def parse(self, model: str, prompt: str, schema: type[T]) -> T | None:
        return await self._parse_with_retry(model, prompt, schema, max_retries=6)

    async def _parse_with_retry(self, model: str, prompt: str, schema: type[T], max_retries: int) -> T | None:
        last_exc: BaseException | None = None
        for attempt in range(max_retries):
            if attempt > 0:
                wait = min(2 ** attempt, 90)
                await asyncio.sleep(wait)
            try:
                if self.provider == "openai":
                    response = await self._client.chat.completions.parse(
                        model=model,
                        messages=[{"role": "user", "content": prompt}],
                        response_format=schema,
                    )
                    return response.choices[0].message.parsed

                if self.provider == "anthropic":
                    response = await self._client.messages.create(
                        model=model,
                        max_tokens=8192,
                        tools=[
                            {
                                "name": "emit_result",
                                "description": "Emit the structured result for this request.",
                                "input_schema": schema.model_json_schema(),
                            }
                        ],
                        tool_choice={"type": "tool", "name": "emit_result"},
                        messages=[{"role": "user", "content": prompt}],
                    )
                    for block in response.content:
                        if block.type == "tool_use":
                            return schema.model_validate(block.input)
                    return None

                # gemini
                response = await self._client.aio.models.generate_content(
                    model=model,
                    contents=prompt,
                    config={"response_mime_type": "application/json", "response_schema": schema},
                )
                parsed = response.parsed
                return parsed if isinstance(parsed, schema) else None

            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                if attempt < max_retries - 1 and self._is_rate_limit(exc):
                    continue
                raise
        raise last_exc  # type: ignore[misc]

    # ------------------------------------------------------------------
    # Batch APIs (OpenAI / Anthropic). Gemini has no equivalent for a plain
    # API key — callers must keep using parse() for it.
    # ------------------------------------------------------------------

    async def submit_batch(self, model: str, schema: type[T], prompts: dict[str, str]) -> str:
        """Submits one provider batch — each prompt keyed by custom_id —
        requesting a structured output per prompt. Returns the provider
        batch id; results come back via read_batch()."""
        if self.provider == "gemini":
            raise NotImplementedError("Gemini has no Batch API for plain API keys")
        if self.provider == "openai":
            requests_lines = [
                json.dumps(
                    {
                        "custom_id": cid,
                        "method": "POST",
                        "url": "/v1/chat/completions",
                        "body": {
                            "model": model,
                            "messages": [{"role": "user", "content": prompt}],
                            "response_format": {
                                "type": "json_schema",
                                "json_schema": {
                                    "name": schema.__name__,
                                    "strict": True,
                                    "schema": schema.model_json_schema(),
                                },
                            },
                        },
                    }
                )
                for cid, prompt in prompts.items()
            ]
            payload = ("\n".join(requests_lines) + "\n").encode()
            file_obj = await self._client.files.create(file=io.BytesIO(payload), purpose="batch")
            batch = await self._client.batches.create(
                input_file_id=file_obj.id,
                endpoint="/v1/chat/completions",
                completion_window="24h",
            )
            return batch.id

        requests = [
            {
                "custom_id": cid,
                "params": {
                    "model": model,
                    "max_tokens": 8192,
                    "tools": [
                        {
                            "name": "emit_result",
                            "description": "Emit the structured result for this request.",
                            "input_schema": schema.model_json_schema(),
                        }
                    ],
                    "tool_choice": {"type": "tool", "name": "emit_result"},
                    "messages": [{"role": "user", "content": prompt}],
                },
            }
            for cid, prompt in prompts.items()
        ]
        batch = await self._client.messages.batches.create(requests=requests)
        return batch.id

    async def poll_batch(self, batch_id: str, interval: float = 30.0, timeout: float = 12 * 3600) -> str:
        """Polls until the batch reaches a terminal state. Returns one of
        'completed', 'failed', 'expired', 'canceled', 'timeout'."""
        deadline = time.monotonic() + timeout
        while True:
            if self.provider == "openai":
                batch = await self._client.batches.retrieve(batch_id)
                status = {
                    "completed": "completed",
                    "failed": "failed",
                    "expired": "expired",
                    "canceling": "canceled",
                    "cancelled": "canceled",
                }.get(batch.status, "in_progress")
            else:
                batch = await self._client.messages.batches.retrieve(batch_id)
                status = "completed" if batch.processing_status == "ended" else "in_progress"
            if status != "in_progress":
                return status
            if time.monotonic() >= deadline:
                return "timeout"
            await asyncio.sleep(interval)

    async def read_batch(self, model: str, schema: type[T], batch_id: str) -> dict[str, T | None]:
        """Downloads the completed batch and returns {custom_id: parsed schema
        instance or None} for every request that produced a parseable result."""
        if self.provider == "openai":
            batch = await self._client.batches.retrieve(batch_id)
            if not batch.output_file_id:
                return {}
            resp = await self._client.files.content(batch.output_file_id)
            if isinstance(resp, bytes):
                payload = resp.decode()
            elif hasattr(resp, "content") and isinstance(resp.content, bytes):
                payload = resp.content.decode()
            else:
                payload = (await resp.read()).decode()
            results: dict[str, T | None] = {}
            for line in payload.splitlines():
                if not line.strip():
                    continue
                obj = json.loads(line)
                cid = obj.get("custom_id")
                if obj.get("error") or obj.get("response", {}).get("status_code") != 200:
                    results[cid] = None
                    continue
                message = obj["response"]["body"].get("choices", [{}])[0].get("message", {})
                content = message.get("content")
                if not content or message.get("refusal"):
                    results[cid] = None
                    continue
                try:
                    results[cid] = schema.model_validate_json(content)
                except Exception:  # noqa: BLE001
                    results[cid] = None
            return results

        results: dict[str, T | None] = {}
        async for item in self._client.messages.batches.results(batch_id):
            cid = item["custom_id"]
            res = item["result"]
            if res.get("type") != "succeeded":
                results[cid] = None
                continue
            parsed = None
            for block in res["message"]["content"]:
                if block.get("type") == "tool_use":
                    parsed = schema.model_validate(block["input"])
                    break
            results[cid] = parsed
        return results
