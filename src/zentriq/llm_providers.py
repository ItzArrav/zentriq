"""LLM provider catalog, BYO-key storage helpers and truthful validation.

One workspace can point runs at any supported provider and any model id. The
deployment-wide OpenRouter key stays the fallback only for the openrouter
provider; every other provider needs the workspace's own key (Ollama/custom
OpenAI-compatible endpoints may use no key when the deployment allows private
targets).
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlparse

import httpx

from .config import get_settings
from .secret_box import decrypt, encrypt
from .security import SSRFGuard

log = logging.getLogger("zentriq.llm_providers")

PROVIDERS: dict[str, dict[str, Any]] = {
    "openrouter": {
        "label": "OpenRouter",
        "style": "openai",
        "base_url": "https://openrouter.ai/api/v1",
        "key_url": "https://openrouter.ai/settings/keys",
        "models": [
            "z-ai/glm-5.3:free",
            "nvidia/nemotron-3.5-super-vl:free",
            "nvidia/nemotron-3-ultra-550b-a55b:free",
            "recursive/flint-v1.1:free",
            "openai/gpt-4o-mini",
            "openai/gpt-4.1-mini",
            "openai/gpt-4o",
            "anthropic/claude-3.5-haiku",
            "google/gemini-2.0-flash-001",
            "meta-llama/llama-3.3-70b-instruct",
        ],
        "requires_key": True,
        "custom_base": False,
    },
    "openai": {
        "label": "OpenAI",
        "style": "openai",
        "base_url": "https://api.openai.com/v1",
        "key_url": "https://platform.openai.com/api-keys",
        "models": ["gpt-4o-mini", "gpt-4.1-mini", "gpt-4o", "o4-mini"],
        "requires_key": True,
        "custom_base": False,
    },
    "anthropic": {
        "label": "Anthropic (Claude)",
        "style": "anthropic",
        "base_url": "https://api.anthropic.com",
        "key_url": "https://console.anthropic.com/settings/keys",
        "models": ["claude-3-5-haiku-latest", "claude-3-7-sonnet-latest", "claude-sonnet-4-20250514"],
        "requires_key": True,
        "custom_base": False,
    },
    "google": {
        "label": "Google Gemini",
        "style": "gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "key_url": "https://aistudio.google.com/apikey",
        "models": ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-2.5-pro"],
        "requires_key": True,
        "custom_base": False,
    },
    "groq": {
        "label": "Groq",
        "style": "openai",
        "base_url": "https://api.groq.com/openai/v1",
        "key_url": "https://console.groq.com/keys",
        "models": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "qwen-2.5-32b"],
        "requires_key": True,
        "custom_base": False,
    },
    "deepseek": {
        "label": "DeepSeek",
        "style": "openai",
        "base_url": "https://api.deepseek.com/v1",
        "key_url": "https://platform.deepseek.com/api_keys",
        "models": ["deepseek-chat", "deepseek-reasoner"],
        "requires_key": True,
        "custom_base": False,
    },
    "mistral": {
        "label": "Mistral",
        "style": "openai",
        "base_url": "https://api.mistral.ai/v1",
        "key_url": "https://console.mistral.ai/api-keys",
        "models": ["mistral-small-latest", "mistral-large-latest"],
        "requires_key": True,
        "custom_base": False,
    },
    "together": {
        "label": "Together AI",
        "style": "openai",
        "base_url": "https://api.together.xyz/v1",
        "key_url": "https://api.together.ai/settings/api-keys",
        "models": [
            "meta-llama/Llama-3.3-70B-Instruct-Turbo",
            "Qwen/Qwen2.5-72B-Instruct-Turbo",
        ],
        "requires_key": True,
        "custom_base": False,
    },
    "xai": {
        "label": "xAI (Grok)",
        "style": "openai",
        "base_url": "https://api.x.ai/v1",
        "key_url": "https://console.x.ai",
        "models": ["grok-3-mini", "grok-4"],
        "requires_key": True,
        "custom_base": False,
    },
    "opencode": {
        "label": "OpenCode Console",
        "style": "openai",
        "base_url": "https://opencode.ai/inference/openai/v1",
        "models_url": "https://opencode.ai/inference/v1/models",
        "key_url": "https://opencode.ai/console",
        "models": [
            "gpt-5.4-mini",
            "claude-sonnet-4-6",
            "claude-haiku-4-5",
            "gemini-3.5-flash",
            "grok-4.5",
            "deepseek-v4.1-flash",
            "qwen3.8-max",
            "kimi-k2.6",
            "glm-5.3",
        ],
        "requires_key": True,
        "custom_base": False,
    },
    "opencode_go": {
        "label": "OpenCode Go",
        "style": "openai",
        "base_url": "https://opencode.ai/inference/go/openai/v1",
        "models_url": "https://opencode.ai/inference/v1/models",
        "key_url": "https://opencode.ai/console",
        "models": [
            "deepseek-v4.1-flash",
            "qwen3.8-max",
            "kimi-k2.6",
            "glm-5.3",
            "minimax-m2.7",
        ],
        "requires_key": True,
        "custom_base": False,
    },
    "ollama": {
        "label": "Ollama (local)",
        "style": "openai",
        "base_url": "http://localhost:11434/v1",
        "key_url": "",
        "models": ["llama3.2", "qwen2.5", "mistral"],
        "requires_key": False,
        "custom_base": True,
    },
    "custom": {
        "label": "Custom OpenAI-compatible",
        "style": "openai",
        "base_url": "",
        "key_url": "",
        "models": [],
        "requires_key": False,
        "custom_base": True,
    },
}


def provider_meta(provider: str | None) -> dict[str, Any]:
    key = (provider or "openrouter").strip().lower()
    return PROVIDERS.get(key, PROVIDERS["openrouter"])


def provider_id(provider: str | None) -> str:
    key = (provider or "openrouter").strip().lower()
    return key if key in PROVIDERS else "openrouter"


def provider_catalog() -> list[dict[str, Any]]:
    """Shape for the console: no secrets, truthful capabilities."""
    out: list[dict[str, Any]] = []
    for key, meta in PROVIDERS.items():
        out.append(
            {
                "id": key,
                "label": meta["label"],
                "style": meta["style"],
                "models": list(meta["models"]),
                "requires_key": bool(meta["requires_key"]),
                "custom_base": bool(meta["custom_base"]),
                "key_url": meta.get("key_url", ""),
                "default_base_url": meta.get("base_url", ""),
            }
        )
    return out


def mask_key(raw: str) -> str:
    cleaned = (raw or "").strip()
    if len(cleaned) <= 14:
        return "…" if cleaned else ""
    return f"{cleaned[:10]}…{cleaned[-4:]}"


def _decrypt_key(enc: str) -> str:
    if not enc:
        return ""
    try:
        return decrypt(enc)
    except Exception:  # noqa: BLE001 - corrupt ciphertext falls back like a missing key
        log.warning("workspace LLM key could not be decrypted")
        return ""


def _explicit_key(ws_settings: dict[str, Any] | None, provider: str) -> tuple[str, str]:
    settings = ws_settings or {}
    keys = settings.get("llm_keys")
    if isinstance(keys, dict):
        entry = keys.get(provider)
        if isinstance(entry, dict):
            hint = str(entry.get("hint") or "")
            enc = str(entry.get("enc") or "")
            if enc:
                return _decrypt_key(enc), hint or mask_key(_decrypt_key(enc))
    # Legacy single-key layout (pre multi-provider): treated as OpenRouter.
    if provider == "openrouter" and settings.get("llm_api_key_enc"):
        enc = str(settings.get("llm_api_key_enc") or "")
        key = _decrypt_key(enc)
        return key, str(settings.get("llm_api_key_hint") or mask_key(key))
    return "", ""


def active_llm_config(
    ws_settings: dict[str, Any] | None,
    server_settings: Any | None = None,
) -> dict[str, Any]:
    """Resolve the workspace's active provider, models and effective key."""
    server = server_settings or get_settings()
    ws = ws_settings or {}
    provider = provider_id(ws.get("llm_provider"))
    meta = provider_meta(provider)
    key, hint = _explicit_key(ws, provider)
    base_urls = ws.get("llm_base_urls") if isinstance(ws.get("llm_base_urls"), dict) else {}
    base_url = str(base_urls.get(provider) or "").strip()
    if not base_url and provider == "custom":
        base_url = str(ws.get("llm_base_url") or "").strip()
    if not base_url:
        base_url = str(meta.get("base_url") or "")
    models_map = ws.get("llm_models") if isinstance(ws.get("llm_models"), dict) else {}
    saved_models = models_map.get(provider) if isinstance(models_map.get(provider), dict) else {}
    legacy_planner = str(ws.get("planner_model") or "") if provider == "openrouter" else ""
    legacy_healer = str(ws.get("healer_model") or "") if provider == "openrouter" else ""
    defaults = meta.get("models") or []
    planner = str(saved_models.get("planner") or legacy_planner or (defaults[0] if defaults else ""))
    healer = str(saved_models.get("healer") or legacy_healer or planner)
    if provider == "openrouter":
        planner = planner or getattr(server, "zentriq_planner_model", "openai/gpt-4o-mini")
        healer = healer or getattr(server, "zentriq_healer_model", planner)
    # Server key fallback only for OpenRouter (the deployment's configured provider).
    server_key = ""
    if provider == "openrouter":
        server_key = str(getattr(server, "openrouter_api_key", "") or "").strip()
    effective_key = key or server_key
    source = "workspace" if key else ("server" if server_key else "none")
    requires_key = bool(meta.get("requires_key"))
    no_key_provider = not requires_key and bool(meta.get("custom_base"))
    if provider == "ollama":
        # Local model server: usable without a key only when private targets are allowed.
        configured = bool(effective_key) or (
            bool(getattr(server, "zentriq_allow_private_targets", False)) and bool(base_url)
        )
    elif provider == "custom":
        # Custom endpoints were SSRF-validated at save time; key is optional.
        configured = bool(base_url)
    else:
        configured = bool(effective_key)
    return {
        "provider": provider,
        "provider_label": str(meta.get("label") or provider),
        "style": str(meta.get("style") or "openai"),
        "api_key": effective_key,
        "workspace_key": key,
        "key_hint": hint,
        "key_source": source,
        "base_url": base_url,
        "planner_model": planner,
        "healer_model": healer,
        "requires_key": requires_key,
        "configured": configured,
        "server_key": bool(server_key),
        "no_key_provider": no_key_provider,
    }


def store_provider_key(settings: dict[str, Any], provider: str, api_key: str) -> dict[str, Any]:
    stored = dict(settings or {})
    keys = dict(stored.get("llm_keys") or {}) if isinstance(stored.get("llm_keys"), dict) else {}
    keys[provider] = {"enc": encrypt(api_key), "hint": mask_key(api_key)}
    stored["llm_keys"] = keys
    if provider == "openrouter":
        stored["llm_api_key_enc"] = keys[provider]["enc"]
        stored["llm_api_key_hint"] = keys[provider]["hint"]
    return stored


def remove_provider_key(settings: dict[str, Any], provider: str) -> dict[str, Any]:
    stored = dict(settings or {})
    keys = dict(stored.get("llm_keys") or {}) if isinstance(stored.get("llm_keys"), dict) else {}
    keys.pop(provider, None)
    stored["llm_keys"] = keys
    if provider == "openrouter":
        stored.pop("llm_api_key_enc", None)
        stored.pop("llm_api_key_hint", None)
    return stored


def store_provider_config(
    settings: dict[str, Any],
    provider: str,
    *,
    base_url: str | None = None,
    planner_model: str | None = None,
    healer_model: str | None = None,
) -> dict[str, Any]:
    stored = dict(settings or {})
    stored["llm_provider"] = provider
    if base_url is not None:
        urls = dict(stored.get("llm_base_urls") or {}) if isinstance(stored.get("llm_base_urls"), dict) else {}
        if base_url:
            urls[provider] = base_url
        else:
            urls.pop(provider, None)
        stored["llm_base_urls"] = urls
        if provider == "custom":
            if base_url:
                stored["llm_base_url"] = base_url
            else:
                stored.pop("llm_base_url", None)
    models = dict(stored.get("llm_models") or {}) if isinstance(stored.get("llm_models"), dict) else {}
    entry = dict(models.get(provider) or {})
    meta = provider_meta(provider)
    defaults = meta.get("models") or []
    if planner_model:
        entry["planner"] = planner_model.strip()[:160]
    if healer_model:
        entry["healer"] = healer_model.strip()[:160]
    if not entry.get("planner"):
        entry["planner"] = defaults[0] if defaults else ""
    if not entry.get("healer"):
        entry["healer"] = entry["planner"]
    models[provider] = entry
    stored["llm_models"] = models
    if provider == "openrouter" or not stored.get("llm_models"):
        if entry.get("planner"):
            stored["planner_model"] = entry["planner"]
        if entry.get("healer"):
            stored["healer_model"] = entry["healer"]
    return stored


async def normalize_base_url(provider: str, base_url: str | None) -> str:
    """Validate a custom OpenAI-compatible endpoint against SSRF abuse."""
    meta = provider_meta(provider)
    if not meta.get("custom_base"):
        return str(meta.get("base_url") or "")
    raw = (base_url or "").strip().rstrip("/")
    if not raw:
        if provider == "ollama":
            raw = str(meta.get("base_url") or "").rstrip("/")
        else:
            raise ValueError("Custom provider needs a base URL (for example https://your-host/v1).")
    parsed = urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Base URL must be http:// or https:// with a hostname.")
    if parsed.username or parsed.password:
        raise ValueError("Credentials in the base URL are not allowed.")
    if parsed.scheme != "https" and not get_settings().zentriq_allow_private_targets:
        raise ValueError("Base URL must use https:// on this deployment (private/plain HTTP endpoints are disabled).")
    guard = SSRFGuard(allow_private=get_settings().zentriq_allow_private_targets)
    try:
        await guard.validate_target(raw)
    except ValueError as exc:
        raise ValueError(f"Base URL blocked: {exc}") from exc
    return raw


async def validate_provider_key(provider: str, api_key: str, base_url: str | None = None) -> dict[str, Any]:
    """Best-effort live key verification for the provider. {verified, label, error}."""
    provider = provider_id(provider)
    meta = provider_meta(provider)
    raw = (api_key or "").strip()
    if provider == "openrouter":
        return await validate_openrouter_key(raw)
    if not raw:
        if meta.get("requires_key"):
            return {"verified": False, "label": "", "error": f"{meta['label']} requires an API key."}
        return {"verified": False, "label": "", "error": ""}
    resolved_base = (base_url or meta.get("base_url") or "").rstrip("/")
    style = meta.get("style")
    headers: dict[str, str] = {}
    params: dict[str, str] | None = None
    url = ""
    try:
        if style == "openai":
            url = str(meta.get("models_url") or f"{resolved_base}/models")
            headers = {"Authorization": f"Bearer {raw}", "Accept": "application/json"}
        elif style == "anthropic":
            if resolved_base.endswith("/v1"):
                url = f"{resolved_base}/models"
            else:
                url = f"{resolved_base}/v1/models"
            headers = {
                "x-api-key": raw,
                "anthropic-version": "2023-06-01",
                "Accept": "application/json",
            }
        elif style == "gemini":
            url = f"{resolved_base}/models"
            params = {"key": raw}
            headers = {"Accept": "application/json"}
        else:
            return {"verified": False, "label": "", "error": ""}
    except Exception:  # noqa: BLE001
        return {"verified": False, "label": "", "error": ""}
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            response = await client.get(url, headers=headers, params=params)
    except httpx.HTTPError:
        return {"verified": False, "label": "", "error": ""}
    if response.status_code in (401, 403):
        return {"verified": False, "label": "", "error": f"{meta['label']} rejected this API key. Check it and try again."}
    if response.status_code == 200:
        label = ""
        try:
            data = response.json()
            if provider == "openrouter":
                label = str((data.get("data") or {}).get("label") or "")
            elif isinstance(data, dict):
                models = data.get("data") or data.get("models") or []
                label = f"{len(models)} models" if isinstance(models, list) and models else ""
        except Exception:  # noqa: BLE001
            label = ""
        return {"verified": True, "label": label, "error": ""}
    # Unknown response: do not block the save, but stay honest about verification.
    return {"verified": False, "label": "", "error": ""}


async def probe_openrouter_key(api_key: str) -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            response = await client.get(
                "https://openrouter.ai/api/v1/auth/key",
                headers={"Authorization": f"Bearer {api_key.strip()}"},
            )
    except httpx.HTTPError:
        return {"verified": False, "label": "", "error": ""}
    if response.status_code in (401, 403):
        return {"verified": False, "label": "", "error": "OpenRouter rejected this API key. Check it and try again."}
    if response.status_code == 200:
        data = (response.json() or {}).get("data") or {}
        return {"verified": True, "label": str(data.get("label") or ""), "error": ""}
    return {"verified": False, "label": "", "error": ""}


validate_openrouter_key = probe_openrouter_key


def stored_provider_key(ws_settings: dict[str, Any] | None, provider: str) -> tuple[str, str]:
    return _explicit_key(ws_settings, provider)
