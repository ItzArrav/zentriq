from __future__ import annotations

import pytest

from zentriq import agents as agents_module
from zentriq.config import get_settings
from zentriq.llm import LLMClient, LLMError, mask_api_key, validate_openrouter_key


def _settings(**overrides):
    settings = get_settings()
    defaults = {"openrouter_api_key": "sk-or-v1-server-key-abcdef123456"}
    defaults.update(overrides)
    for key, value in defaults.items():
        setattr(settings, key, value)
    return settings


def test_llm_client_prefers_workspace_key_over_server_key():
    settings = _settings()
    client = LLMClient(settings, api_key="sk-or-v1-my-own-key-987654321")
    assert client.enabled is True
    assert client.key_source == "workspace"
    assert client._headers()["Authorization"] == "Bearer sk-or-v1-my-own-key-987654321"


def test_llm_client_falls_back_to_server_key():
    settings = _settings()
    client = LLMClient(settings)
    assert client.key_source == "server"
    assert client._headers()["Authorization"] == "Bearer sk-or-v1-server-key-abcdef123456"


def test_llm_client_enabled_without_any_key():
    settings = _settings(openrouter_api_key="")
    assert LLMClient(settings).enabled is False
    assert LLMClient(settings, api_key="sk-or-v1-own").enabled is True


def test_mask_api_key_never_leaks_the_secret():
    raw = "sk-or-v1-0123456789abcdefGHIJ"
    hint = mask_api_key(raw)
    assert hint == "sk-or-v1-0…GHIJ"
    assert "0123456789abcdef" not in hint
    assert mask_api_key("short") == "…"


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict | None = None) -> None:
        self.status_code = status_code
        self._payload = payload or {}

    def json(self) -> dict:
        return self._payload


class _FakeClient:
    status = 200
    payload = {"data": {"label": "arrav-key"}}
    fail = False

    def __init__(self, *args, **kwargs) -> None:
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc) -> None:
        return None

    async def get(self, url, headers=None) -> _FakeResponse:
        if self.fail:
            import httpx

            raise httpx.ConnectError("down")
        return _FakeResponse(self.status, self.payload)


@pytest.mark.asyncio
async def test_validate_openrouter_key_verified_and_rejected(monkeypatch):
    from zentriq import llm as llm_module

    monkeypatch.setattr(llm_module.httpx, "AsyncClient", _FakeClient)
    result = await validate_openrouter_key("sk-or-v1-good")
    assert result == {"verified": True, "label": "arrav-key", "error": ""}
    _FakeClient.status = 401
    result = await validate_openrouter_key("sk-or-v1-bad")
    assert result["verified"] is False
    assert "rejected" in result["error"]
    # network failure is honest but non-blocking
    _FakeClient.status = 200
    _FakeClient.fail = True
    result = await validate_openrouter_key("sk-or-v1-x")
    assert result == {"verified": False, "label": "", "error": ""}


@pytest.mark.asyncio
async def test_plan_tests_threads_the_workspace_key_to_the_client(monkeypatch, snapshot):
    captured = {}

    class CapturingClient:
        def __init__(self, settings=None, api_key=None, provider=None, base_url=None):
            captured["api_key"] = api_key
            captured["provider"] = provider
            self.enabled = True

        async def chat(self, **kwargs):
            raise LLMError("offline test")

    monkeypatch.setattr(agents_module, "LLMClient", CapturingClient)
    plan, usage, used_llm = await agents_module.plan_tests(
        dict(snapshot), client=None, llm_api_key="sk-or-v1-workspace-key"
    )
    assert captured["api_key"] == "sk-or-v1-workspace-key"
    assert used_llm is False
    assert plan.test_cases, "deterministic fallback must still produce a plan"
