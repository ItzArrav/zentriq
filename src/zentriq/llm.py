"""LLM client with multi-provider BYOK support and strict JSON structured outputs.

Providers:
  - OpenRouter and OpenAI-compatible HTTP APIs (OpenAI, Groq, DeepSeek, Mistral,
    Together, xAI, Ollama, custom endpoints) via `/chat/completions`.
  - Anthropic Messages API via tool use for structured output.
  - Google Gemini via `generateContent` with JSON response mode.

Order of attempts for OpenAI-style APIs:
  1. strict json_schema response_format
  2. generic json_object response_format
  3. plain completion (when a provider rejects both response_format shapes)
  4. caller-provided deterministic fallback (no LLM at all)
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from dataclasses import dataclass
from urllib.parse import quote

import httpx

from .config import Settings, get_settings
from .llm_providers import mask_key as _mask_key
from .llm_providers import provider_id, provider_meta
from .llm_providers import validate_openrouter_key as _validate_openrouter_key

mask_api_key = _mask_key
validate_openrouter_key = _validate_openrouter_key

log = logging.getLogger("zentriq.llm")


class LLMError(RuntimeError):
    pass


@dataclass
class LLMResponse:
    content: str
    model: str
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0
    via: str = "json_schema"


def sanitize_strict_schema(schema: dict) -> dict:
    """Force a pydantic JSON schema into OpenAI-strict shape.

    Strict mode requires ``additionalProperties: false`` and every property in
    ``required`` on *every* object, and rejects ``default``/``format`` keys.
    """

    def clean(node: object) -> object:
        if not isinstance(node, dict):
            return node
        node.pop("default", None)
        node.pop("format", None)
        node.pop("title", None)
        props = node.get("properties")
        if isinstance(props, dict):
            node["additionalProperties"] = False
            node["required"] = list(props.keys())
            for value in props.values():
                clean(value)
        for key in ("anyOf", "oneOf", "allOf"):
            for value in node.get(key, []) or []:
                clean(value)
        if isinstance(node.get("items"), dict):
            clean(node["items"])
        for value in (node.get("$defs") or {}).values():
            clean(value)
        return node

    return clean(schema)  # type: ignore[return-value]


class LLMClient:
    def __init__(
        self,
        settings: Settings | None = None,
        api_key: str | None = None,
        provider: str | None = None,
        base_url: str | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.provider = provider_id(provider)
        self.meta = provider_meta(self.provider)
        self.style = str(self.meta.get("style") or "openai")
        self.provider_label = str(self.meta.get("label") or self.provider)
        override = (api_key or "").strip()
        if self.provider == "openrouter":
            self.api_key = override or self.settings.openrouter_api_key.strip()
            self.key_source = "workspace" if override else "server"
            default_base = (self.settings.openrouter_base_url or self.meta.get("base_url") or "").strip()
        else:
            self.api_key = override
            self.key_source = "workspace" if override else "none"
            default_base = str(self.meta.get("base_url") or "").strip()
        self.base_url = (base_url or default_base).strip().rstrip("/")

    @property
    def enabled(self) -> bool:
        if self.provider == "openrouter":
            return bool(self.api_key)
        if self.meta.get("requires_key"):
            return bool(self.api_key)
        if not self.base_url:
            return False
        if self.provider == "custom":
            return True
        # Local Ollama without a key is only reachable when private targets are allowed.
        return bool(self.api_key) or bool(self.settings.zentriq_allow_private_targets)

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.style == "anthropic":
            if self.api_key:
                headers["x-api-key"] = self.api_key
            headers["anthropic-version"] = "2023-06-01"
            return headers
        if self.style == "gemini":
            return headers
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        if self.provider == "openrouter":
            headers["HTTP-Referer"] = self.settings.openrouter_site_url
            headers["X-Title"] = self.settings.openrouter_app_name
        return headers

    async def chat(
        self,
        *,
        system: str,
        user: str,
        model: str,
        temperature: float = 0.15,
        schema: dict | None = None,
        schema_name: str = "zentriq_output",
        max_tokens: int = 6000,
    ) -> LLMResponse:
        if not self.enabled:
            raise LLMError(f"{self.provider_label} is not configured")
        if self.style == "anthropic":
            return await self._chat_anthropic(
                system=system,
                user=user,
                model=model,
                temperature=temperature,
                schema=schema,
                schema_name=schema_name,
                max_tokens=max_tokens,
            )
        if self.style == "gemini":
            return await self._chat_gemini(
                system=system,
                user=user,
                model=model,
                temperature=temperature,
                schema=schema,
                max_tokens=max_tokens,
            )
        return await self._chat_openai_compatible(
            system=system,
            user=user,
            model=model,
            temperature=temperature,
            schema=schema,
            schema_name=schema_name,
            max_tokens=max_tokens,
        )

    async def _chat_openai_compatible(
        self,
        *,
        system: str,
        user: str,
        model: str,
        temperature: float,
        schema: dict | None,
        schema_name: str,
        max_tokens: int,
    ) -> LLMResponse:
        if not self.base_url:
            raise LLMError(f"{self.provider_label} base URL is not configured")
        endpoint = self.base_url if self.base_url.endswith("/chat/completions") else f"{self.base_url}/chat/completions"
        payload: dict = {
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        if schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": schema_name, "strict": True, "schema": schema},
            }
        else:
            payload["response_format"] = {"type": "json_object"}

        async with httpx.AsyncClient(timeout=self.settings.zentriq_llm_timeout) as client:
            response = await self._post_with_retry(client, endpoint, payload)

            if response.status_code == 402 and self.provider == "openrouter":
                match = re.search(r"can only afford (\d+)", response.text)
                affordable = int(match.group(1)) if match else 0
                current = int(payload.get("max_tokens") or 0)
                reduced = max(600, min(current - 1, affordable - 120)) if affordable else max(600, current - 800)
                if reduced < current:
                    payload["max_tokens"] = reduced
                    log.warning("OpenRouter credit limit; retrying with max_tokens=%s", reduced)
                    response = await self._post_with_retry(client, endpoint, payload)
                if response.status_code == 402:
                    raise LLMError(f"OpenRouter 402: {response.text[:400]}")

            if response.status_code >= 400 and schema is not None:
                # Provider/model rejected strict schema -> degrade to json_object.
                payload["response_format"] = {"type": "json_object"}
                response = await self._post_with_retry(client, endpoint, payload)
                if response.status_code >= 400:
                    # Some self-hosted/older servers reject response_format entirely.
                    payload.pop("response_format", None)
                    response = await self._post_with_retry(client, endpoint, payload)
                if response.status_code < 400:
                    data = response.json()
                    return self._to_result(
                        data,
                        model,
                        via="gemini_json" if self.style == "gemini" else "json_object",
                    )

            if response.status_code >= 400:
                raise LLMError(f"{self.provider_label} {response.status_code}: {response.text[:400]}")
            return self._to_result(data=response.json(), model=model, via="json_schema" if schema else "json_object")

    async def _chat_anthropic(
        self,
        *,
        system: str,
        user: str,
        model: str,
        temperature: float,
        schema: dict | None,
        schema_name: str,
        max_tokens: int,
    ) -> LLMResponse:
        base = self.base_url or "https://api.anthropic.com"
        if base.endswith("/messages"):
            endpoint = base
        elif base.endswith("/v1"):
            endpoint = f"{base}/messages"
        else:
            endpoint = f"{base}/v1/messages"
        payload: dict = {
            "model": model,
            "max_tokens": max(128, min(int(max_tokens), 8192)),
            "temperature": temperature,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        }
        if schema is not None:
            payload["tools"] = [
                {
                    "name": schema_name[:64],
                    "description": "Return the structured result for this request.",
                    "input_schema": schema,
                }
            ]
            payload["tool_choice"] = {"type": "tool", "name": schema_name[:64]}
        async with httpx.AsyncClient(timeout=self.settings.zentriq_llm_timeout) as client:
            response = await self._send_with_retry(client, "POST", endpoint, headers=self._headers(), json_body=payload)
        if response.status_code >= 400:
            raise LLMError(f"{self.provider_label} {response.status_code}: {response.text[:400]}")
        data = response.json()
        blocks = (data.get("content") or []) if isinstance(data, dict) else []
        content = ""
        via = "anthropic_text"
        for block in blocks:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and isinstance(block.get("input"), (dict, list)):
                content = json.dumps(block["input"], ensure_ascii=False)
                via = "anthropic_tool"
                break
            if block.get("type") == "text" and block.get("text"):
                content = str(block["text"])
        if not content:
            raise LLMError(f"{self.provider_label} returned no content")
        usage = data.get("usage") or {}
        return LLMResponse(
            content=content,
            model=str(data.get("model") or model),
            tokens_in=int(usage.get("input_tokens") or 0),
            tokens_out=int(usage.get("output_tokens") or 0),
            cost_usd=0.0,
            via=via,
        )

    async def _chat_gemini(
        self,
        *,
        system: str,
        user: str,
        model: str,
        temperature: float,
        schema: dict | None,
        max_tokens: int,
    ) -> LLMResponse:
        base = (self.base_url or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
        endpoint = f"{base}/models/{quote(model, safe='')}:generateContent"
        system_text = system
        if schema is not None:
            system_text += (
                "\n\nReturn ONLY valid JSON matching this JSON schema:\n"
                + json.dumps(schema, ensure_ascii=False)
            )
        payload = {
            "system_instruction": {"parts": [{"text": system_text}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
                "responseMimeType": "application/json",
            },
        }
        params = {"key": self.api_key} if self.api_key else None
        async with httpx.AsyncClient(timeout=self.settings.zentriq_llm_timeout) as client:
            response = await self._send_with_retry(
                client, "POST", endpoint, headers=self._headers(), json_body=payload, params=params
            )
        if response.status_code >= 400:
            raise LLMError(f"{self.provider_label} {response.status_code}: {response.text[:400]}")
        data = response.json()
        candidates = data.get("candidates") or []
        if not candidates:
            raise LLMError(f"{self.provider_label} returned no candidates")
        candidate = candidates[0] or {}
        parts = ((candidate.get("content") or {}).get("parts")) or []
        text = "".join(str(part.get("text") or "") for part in parts if isinstance(part, dict))
        if not text:
            raise LLMError(
                f"{self.provider_label} returned no content ({candidate.get('finishReason') or 'empty'})"
            )
        usage = data.get("usageMetadata") or {}
        return LLMResponse(
            content=text,
            model=str(data.get("modelVersion") or model),
            tokens_in=int(usage.get("promptTokenCount") or 0),
            tokens_out=int(usage.get("candidatesTokenCount") or 0),
            cost_usd=0.0,
            via="gemini_json",
        )

    async def _post_with_retry(self, client: httpx.AsyncClient, url: str, payload: dict) -> httpx.Response:
        return await self._send_with_retry(client, "POST", url, headers=self._headers(), json_body=payload)

    async def _send_with_retry(
        self,
        client: httpx.AsyncClient,
        method: str,
        url: str,
        *,
        headers: dict[str, str],
        json_body: dict | None = None,
        params: dict | None = None,
    ) -> httpx.Response:
        last: httpx.Response | None = None
        for attempt in range(3):
            try:
                if method.upper() == "POST":
                    resp = await client.post(url, headers=headers, json=json_body, params=params)
                else:
                    resp = await client.get(url, headers=headers, params=params)
            except httpx.HTTPError as exc:
                last = None
                if attempt >= 1:
                    raise LLMError(f"LLM request failed: {exc}") from exc
                await asyncio.sleep(0.6)
                continue
            if resp.status_code in (408, 425, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524) and attempt < 2:
                last = resp
                log.warning(
                    "LLM transient HTTP %s (attempt %s/3); retrying: %s",
                    resp.status_code,
                    attempt + 1,
                    resp.text[:200],
                )
                await asyncio.sleep(2.0 * (attempt + 1))
                continue
            return resp
        return last  # type: ignore[return-value]

    @staticmethod
    def _to_result(data: dict, model: str, via: str) -> LLMResponse:
        choices = data.get("choices") or []
        if not choices:
            raise LLMError(f"Empty completion: {str(data)[:300]}")
        message = choices[0].get("message") or {}
        content = message.get("content")
        if isinstance(content, list):
            content = "".join(
                str(part.get("text") or "") for part in content if isinstance(part, dict)
            )
        if not content:
            raise LLMError(f"Model returned no content ({message.get('refusal') or 'empty'})")
        usage = data.get("usage") or {}
        return LLMResponse(
            content=str(content),
            model=data.get("model") or model,
            tokens_in=int(usage.get("prompt_tokens") or 0),
            tokens_out=int(usage.get("completion_tokens") or 0),
            cost_usd=float(usage.get("cost") or usage.get("total_cost") or 0.0),
            via=via,
        )


def usage_dict(resp: LLMResponse | None) -> dict:
    if resp is None:
        return {"tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0, "via": "deterministic"}
    return {
        "tokens_in": resp.tokens_in,
        "tokens_out": resp.tokens_out,
        "cost_usd": resp.cost_usd,
        "via": resp.via,
        "model": resp.model,
    }
