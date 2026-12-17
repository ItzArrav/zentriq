"""OpenRouter client with strict JSON-schema structured outputs.

Order of attempts:
  1. ``response_format={"type": "json_schema", "strict": true}``
  2. ``response_format={"type": "json_object"}`` for models that reject strict mode
  3. caller-provided deterministic fallback (no LLM at all)
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass

import httpx

from .config import Settings, get_settings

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
    def __init__(self, settings: Settings | None = None, api_key: str | None = None) -> None:
        self.settings = settings or get_settings()
        # A workspace's own key (bring-your-own) wins; the deployment key is the fallback.
        override = (api_key or "").strip()
        self.api_key = override or self.settings.openrouter_api_key.strip()
        self.key_source = "workspace" if override else "server"

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": self.settings.openrouter_site_url,
            "X-Title": self.settings.openrouter_app_name,
        }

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
            raise LLMError("OPENROUTER_API_KEY is not configured")

        base = self.settings.openrouter_base_url.rstrip("/")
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
            response = await self._post_with_retry(client, f"{base}/chat/completions", payload)

            if response.status_code == 402:
                # OpenRouter returns 402 when the requested max_tokens exceeds the
                # remaining credit. Retry once with the affordable budget instead
                # of dropping straight to the deterministic planner.
                match = re.search(r"can only afford (\d+)", response.text)
                affordable = int(match.group(1)) if match else 0
                current = int(payload.get("max_tokens") or 0)
                reduced = max(600, min(current - 1, affordable - 120)) if affordable else max(600, current - 800)
                if reduced < current:
                    payload["max_tokens"] = reduced
                    log.warning("OpenRouter credit limit; retrying with max_tokens=%s", reduced)
                    response = await self._post_with_retry(client, f"{base}/chat/completions", payload)
                if response.status_code == 402:
                    raise LLMError(f"OpenRouter 402: {response.text[:400]}")

            if response.status_code >= 400 and schema is not None:
                # Provider/model rejected strict schema -> degrade to json_object.
                payload["response_format"] = {"type": "json_object"}
                response = await self._post_with_retry(client, f"{base}/chat/completions", payload)
                if response.status_code < 400:
                    data = response.json()
                    return self._to_result(data, model, via="json_object")

            if response.status_code >= 400:
                raise LLMError(f"OpenRouter {response.status_code}: {response.text[:400]}")

            data = response.json()
            return self._to_result(data, model, via="json_schema" if schema else "json_object")

    async def _post_with_retry(self, client: httpx.AsyncClient, url: str, payload: dict) -> httpx.Response:
        last: httpx.Response | None = None
        for attempt in range(3):
            try:
                resp = await client.post(url, headers=self._headers(), json=payload)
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
        if not content:
            raise LLMError(f"Model returned no content ({message.get('refusal') or 'empty'})")
        usage = data.get("usage") or {}
        return LLMResponse(
            content=content,
            model=data.get("model") or model,
            tokens_in=int(usage.get("prompt_tokens") or 0),
            tokens_out=int(usage.get("completion_tokens") or 0),
            cost_usd=float(usage.get("cost") or 0.0),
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


OPENROUTER_KEY_URL = "https://openrouter.ai/api/v1/auth/key"


def mask_api_key(raw: str) -> str:
    """A non-reversible hint for UI display, e.g. `sk-or-v1…9f2c`."""
    cleaned = (raw or "").strip()
    if len(cleaned) <= 14:
        return "…"
    return f"{cleaned[:10]}…{cleaned[-4:]}"


async def validate_openrouter_key(api_key: str) -> dict:
    """Best-effort validation. Returns {verified, label, error} with a safe message."""
    import httpx

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            response = await client.get(
                OPENROUTER_KEY_URL, headers={"Authorization": f"Bearer {api_key.strip()}"}
            )
    except httpx.HTTPError:
        return {"verified": False, "label": "", "error": ""}
    if response.status_code in (401, 403):
        return {"verified": False, "label": "", "error": "OpenRouter rejected this key. Check it and try again."}
    if response.status_code == 200:
        data = (response.json() or {}).get("data") or {}
        return {"verified": True, "label": str(data.get("label") or ""), "error": ""}
    # Unexpected status: do not block the save, but be honest that it is unverified.
    return {"verified": False, "label": "", "error": ""}
