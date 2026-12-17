from __future__ import annotations

import pytest

from zentriq import llm as llm_module
from zentriq import llm_providers
from zentriq.config import get_settings
from zentriq.llm import LLMClient, LLMError
from zentriq.llm_providers import (
    active_llm_config,
    normalize_base_url,
    provider_catalog,
    remove_provider_key,
    store_provider_config,
    store_provider_key,
    validate_provider_key,
)


def _settings(**overrides):
    settings = get_settings()
    defaults = {
        "openrouter_api_key": "sk-or-v1-server-fallback-123456",
        "zentriq_allow_private_targets": False,
        "zentriq_llm_timeout": 5.0,
    }
    defaults.update(overrides)
    for key, value in defaults.items():
        setattr(settings, key, value)
    return settings


def test_catalog_covers_multiple_providers_and_styles():
    ids = {p["id"] for p in provider_catalog()}
    assert {"openrouter", "openai", "anthropic", "google", "groq", "deepseek", "mistral", "together", "xai", "opencode", "opencode_go", "ollama", "custom"} <= ids
    styles = {p["id"]: p["style"] for p in provider_catalog()}
    assert styles["openai"] == "openai"
    assert styles["anthropic"] == "anthropic"
    assert styles["google"] == "gemini"


def test_opencode_providers_point_at_console_gateway():
    payg = llm_providers.provider_meta("opencode")
    go = llm_providers.provider_meta("opencode_go")
    assert payg["base_url"] == "https://opencode.ai/inference/openai/v1"
    assert payg["models_url"] == "https://opencode.ai/inference/v1/models"
    assert go["base_url"] == "https://opencode.ai/inference/go/openai/v1"
    assert llm_providers.provider_meta("anthropic")["label"] == "Anthropic (Claude)"
    assert llm_providers.provider_meta("xai")["label"] == "xAI (Grok)"


def test_workspace_provider_config_encrypts_keys_and_reports_truthfully():
    settings = _settings()
    ws: dict = {}
    ws = store_provider_key(ws, "openai", "sk-openai-secret-key-1234567890")
    ws = store_provider_config(ws, "openai", planner_model="gpt-4.1-mini", healer_model="gpt-4o-mini")
    assert "sk-openai-secret-key-1234567890" not in str(ws)
    cfg = active_llm_config(ws, settings)
    assert cfg["provider"] == "openai"
    assert cfg["key_source"] == "workspace"
    assert cfg["workspace_key"] == "sk-openai-secret-key-1234567890"
    assert cfg["planner_model"] == "gpt-4.1-mini"
    assert cfg["healer_model"] == "gpt-4o-mini"
    assert cfg["configured"] is True
    assert cfg["key_hint"].startswith("sk-openai-")


def test_openrouter_falls_back_to_server_key_but_other_providers_do_not():
    settings = _settings()
    # Default/legacy OpenRouter layout uses the deployment key.
    legacy_ws = {"planner_model": "openai/gpt-4o-mini"}
    cfg = active_llm_config(legacy_ws, settings)
    assert cfg["provider"] == "openrouter"
    assert cfg["key_source"] == "server"
    assert cfg["configured"] is True
    assert cfg["workspace_key"] == ""
    # Selecting OpenAI without its own key must not silently use the OpenRouter key.
    ws = store_provider_config({}, "openai", planner_model="gpt-4o-mini")
    cfg2 = active_llm_config(ws, settings)
    assert cfg2["provider"] == "openai"
    assert cfg2["key_source"] == "none"
    assert cfg2["configured"] is False


def test_provider_switching_keeps_each_saved_key():
    settings = _settings()
    ws = store_provider_key({}, "openai", "sk-openai-key-123456789")
    ws = store_provider_config(ws, "openai", planner_model="gpt-4.1-mini")
    ws = store_provider_key(ws, "anthropic", "sk-ant-secret-key-123456789")
    ws = store_provider_config(ws, "anthropic", planner_model="claude-3-5-haiku-latest")
    cfg_openai = active_llm_config(ws, settings)
    assert cfg_openai["provider"] == "anthropic"
    # remove one key, the other survives
    ws = remove_provider_key(ws, "anthropic")
    ws = store_provider_config(ws, "openai")
    cfg = active_llm_config(ws, settings)
    assert cfg["workspace_key"] == "sk-openai-key-123456789"
    assert cfg["planner_model"] == "gpt-4.1-mini"


@pytest.mark.asyncio
async def test_custom_base_url_guard_blocks_ssrf_and_plain_http(monkeypatch):
    _settings(zentriq_allow_private_targets=False)
    with pytest.raises(ValueError, match="https"):
        await normalize_base_url("custom", "http://example.com/v1")
    with pytest.raises(ValueError, match="SSRF|blocked|private|loopback|reserved"):
        await normalize_base_url("custom", "https://127.0.0.1/v1")
    with pytest.raises(ValueError, match="base URL"):
        await normalize_base_url("custom", "")
    # With private targets explicitly allowed (self-hosted), local endpoints pass.
    _settings(zentriq_allow_private_targets=True)
    assert await normalize_base_url("ollama", "http://127.0.0.1:11434/v1") == "http://127.0.0.1:11434/v1"
    _settings(zentriq_allow_private_targets=False)


class _Resp:
    def __init__(self, status: int, payload: dict) -> None:
        self.status_code = status
        self._payload = payload

    def json(self) -> dict:
        return self._payload


def _fake_async_client(handler):
    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc) -> None:
            return None

        async def get(self, url, headers=None, params=None):
            return handler("GET", url, headers, params, None)

        async def post(self, url, headers=None, json=None, params=None):
            return handler("POST", url, headers, params, json)

    return FakeClient


@pytest.mark.asyncio
async def test_validate_provider_key_covers_openai_anthropic_and_gemini(monkeypatch):
    _settings()
    calls = []

    def handler(method, url, headers, params, body):
        calls.append((method, url, headers, params))
        return _Resp(200, {"data": [{"id": "m1"}, {"id": "m2"}]})

    monkeypatch.setattr(llm_providers.httpx, "AsyncClient", _fake_async_client(handler))
    res = await validate_provider_key("openai", "sk-test-key-123456", "https://api.openai.com/v1")
    assert res["verified"] is True
    assert calls[-1][1] == "https://api.openai.com/v1/models"
    assert calls[-1][2]["Authorization"] == "Bearer sk-test-key-123456"
    res = await validate_provider_key("anthropic", "sk-ant-test-123456")
    assert calls[-1][1].endswith("/v1/models")
    assert calls[-1][2]["x-api-key"] == "sk-ant-test-123456"
    assert calls[-1][2]["anthropic-version"]
    res = await validate_provider_key("google", "AIza-test-key-123456")
    assert calls[-1][1].endswith("/models")
    assert calls[-1][3] == {"key": "AIza-test-key-123456"}

    def reject(method, url, headers, params, body):
        return _Resp(401, {"error": "bad key"})

    monkeypatch.setattr(llm_providers.httpx, "AsyncClient", _fake_async_client(reject))
    res = await validate_provider_key("openai", "sk-bad", "https://api.openai.com/v1")
    assert res["error"] and "OpenAI" in res["error"]


@pytest.mark.asyncio
async def test_llm_client_openai_compatible_chat(monkeypatch):
    settings = _settings()
    captured = {}

    def handler(method, url, headers, params, body):
        captured["url"] = url
        captured["headers"] = headers
        captured["body"] = body
        return _Resp(
            200,
            {
                "model": "gpt-4.1-mini",
                "choices": [{"message": {"content": "{\"ok\": true}"}}],
                "usage": {"prompt_tokens": 12, "completion_tokens": 7, "cost": 0.0002},
            },
        )

    monkeypatch.setattr(llm_module.httpx, "AsyncClient", _fake_async_client(handler))
    client = LLMClient(settings, api_key="sk-openai-test-key", provider="openai")
    resp = await client.chat(system="sys", user="hi", model="gpt-4.1-mini", schema={"type": "object"})
    assert captured["url"] == "https://api.openai.com/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer sk-openai-test-key"
    assert captured["body"]["model"] == "gpt-4.1-mini"
    assert resp.content == '{"ok": true}'
    assert resp.tokens_in == 12 and resp.tokens_out == 7


@pytest.mark.asyncio
async def test_llm_client_anthropic_tool_use_chat(monkeypatch):
    settings = _settings()
    captured = {}

    def handler(method, url, headers, params, body):
        captured.update({"url": url, "headers": headers, "body": body})
        return _Resp(
            200,
            {
                "model": "claude-3-5-haiku-latest",
                "content": [{"type": "tool_use", "name": "zentriq_output", "input": {"answer": "ok"}}],
                "usage": {"input_tokens": 20, "output_tokens": 5},
            },
        )

    monkeypatch.setattr(llm_module.httpx, "AsyncClient", _fake_async_client(handler))
    client = LLMClient(settings, api_key="sk-ant-test-key", provider="anthropic")
    resp = await client.chat(system="sys", user="hi", model="claude-3-5-haiku-latest", schema={"type": "object", "properties": {}})
    assert captured["url"] == "https://api.anthropic.com/v1/messages"
    assert captured["headers"]["x-api-key"] == "sk-ant-test-key"
    assert captured["body"]["tools"][0]["name"] == "zentriq_output"
    assert resp.content == '{"answer": "ok"}'
    assert resp.via == "anthropic_tool"


@pytest.mark.asyncio
async def test_llm_client_gemini_json_chat(monkeypatch):
    settings = _settings()
    captured = {}

    def handler(method, url, headers, params, body):
        captured.update({"url": url, "params": params, "body": body})
        return _Resp(
            200,
            {
                "modelVersion": "gemini-2.0-flash",
                "candidates": [{"content": {"parts": [{"text": "{\"ok\": true}"}]}}],
                "usageMetadata": {"promptTokenCount": 30, "candidatesTokenCount": 9},
            },
        )

    monkeypatch.setattr(llm_module.httpx, "AsyncClient", _fake_async_client(handler))
    client = LLMClient(settings, api_key="AIza-test-key", provider="google")
    resp = await client.chat(system="sys", user="hi", model="gemini-2.0-flash", schema={"type": "object"})
    assert captured["url"] == "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
    assert captured["params"] == {"key": "AIza-test-key"}
    assert resp.content == '{"ok": true}'
    assert resp.tokens_in == 30 and resp.tokens_out == 9


@pytest.mark.asyncio
async def test_llm_client_openai_provider_without_key_raises_not_silently_openrouter(monkeypatch):
    settings = _settings()
    client = LLMClient(settings, provider="openai", api_key="")
    assert client.enabled is False
    with pytest.raises(LLMError, match="OpenAI is not configured"):
        await client.chat(system="s", user="u", model="gpt-4o-mini")


def test_custom_endpoint_keyless_configurable_when_validated():
    settings = _settings()
    ws = store_provider_config({"llm_base_urls": {"custom": "https://llm.example.com/v1"}}, "custom", planner_model="my-model")
    cfg = active_llm_config(ws, settings)
    assert cfg["provider"] == "custom"
    assert cfg["configured"] is True
    assert cfg["base_url"] == "https://llm.example.com/v1"
    assert cfg["planner_model"] == "my-model"
