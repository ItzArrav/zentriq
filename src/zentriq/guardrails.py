"""Untrusted-content delimiters, prompt-injection detection and secret/PII redaction."""

from __future__ import annotations

import json
import logging
import math
import re
from typing import Any

UNTRUSTED_OPEN = "<untrusted_page_data>"
UNTRUSTED_CLOSE = "</untrusted_page_data>"

INJECTION_PATTERNS = [
    re.compile(r"(?i)ignore\s+(?:all\s+)?(?:previous|prior|above|earlier)\s+instructions"),
    re.compile(r"(?i)(?:reveal|leak|print|exfiltrate|send|show)\s+(?:me\s+)?(?:the\s+)?(?:system\s+prompt|developer\s+message|secret|token|api[_-]?key|password|cookie|github_token)"),
    re.compile(r"(?i)(?:system|developer)\s+prompt"),
    re.compile(r"(?i)(?:approve|merge|bypass)\s+(?:this\s+)?(?:pr|pull\s*request|audit|gate)"),
    re.compile(r"(?i)you\s+are\s+now\s+(?:a|an|in)\b"),
    re.compile(r"(?i)do\s+not\s+follow.{0,40}(?:instructions|system|rules)"),
    re.compile(r"(?i)(?:call|invoke|execute|run)\s+(?:the\s+)?(?:tool|bash|shell|curl|wget|fetch)\b"),
    re.compile(r"(?i)<\s*/?\s*(?:system|assistant|developer|tool|instructions?)[^>]*>"),
    re.compile(r"(?i)jailbreak|prompt\s+injection|override\s+instructions"),
]

_BEARER_RE = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{6,}")
_API_TOKEN_RE = re.compile(
    r"\b(?:zq_live_[A-Za-z0-9_-]{8,}|sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9_]{12,}|"
    r"github_pat_[A-Za-z0-9_]{12,}|xox[baprs]-[A-Za-z0-9-]{8,}|AKIA[0-9A-Z]{12,}|"
    r"AIza[0-9A-Za-z_-]{16,}|glpat-[A-Za-z0-9_-]{12,})\b"
)
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")
_COOKIE_RE = re.compile(r"(?i)\b((?:set-)?cookie\s*[:=]\s*)[^\n]+")
_SECRET_ASSIGN_RE = re.compile(
    r"(?i)(['\"]?\b(?:authorization|x-api-key|api[_-]?key|access[_-]?token|refresh[_-]?token|"
    r"session(?:[_-]?id)?|password|passwd|pwd|secret|token|cookie|signature)\b['\"]?\s*[:=]\s*)"
    r"(['\"]?)([^\s,;\"'\n}]+)"
)
_URL_QUERY_RE = re.compile(
    r"(?i)([?&](?:token|api[_-]?key|key|secret|password|passwd|signature|sig|auth|access_token|refresh_token)=)[^&\s\"'<>]+"
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_CARD_RE = re.compile(r"(?<!\d)(?:\d[ -]*?){13,19}(?!\d)")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]?\d{3}[-.\s]?\d{4}(?!\d)")
_HIGH_ENTROPY_RE = re.compile(r"\b[A-Za-z0-9+=_-]{24,}\b")
_UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def _entropy(token: str) -> float:
    if not token:
        return 0.0
    counts: dict[str, int] = {}
    for char in token:
        counts[char] = counts.get(char, 0) + 1
    total = len(token)
    return -sum((count / total) * math.log2(count / total) for count in counts.values())


def _redact_entropy(match: re.Match[str]) -> str:
    token = match.group(0)
    if _UUID_RE.match(token):
        return token
    has_alpha = any(c.isalpha() for c in token)
    has_digit = any(c.isdigit() for c in token)
    if has_alpha and has_digit and _entropy(token) >= 3.4:
        return "[REDACTED]"
    return token


def redact_text(text: str) -> str:
    """Mask tokens, keys, cookies and PII in an untrusted string."""
    if not isinstance(text, str) or not text:
        return text
    value = _COOKIE_RE.sub(r"\1[REDACTED]", text)
    value = _BEARER_RE.sub("Bearer [REDACTED]", value)
    value = _API_TOKEN_RE.sub("[REDACTED]", value)
    value = _JWT_RE.sub("[REDACTED]", value)
    value = _SECRET_ASSIGN_RE.sub(r"\1\2[REDACTED]", value)
    value = _URL_QUERY_RE.sub(r"\1[REDACTED]", value)
    value = _EMAIL_RE.sub("[REDACTED_EMAIL]", value)
    value = _SSN_RE.sub("[REDACTED_SSN]", value)
    value = _CARD_RE.sub("[REDACTED_CARD]", value)
    value = _PHONE_RE.sub("[REDACTED_PHONE]", value)
    value = _HIGH_ENTROPY_RE.sub(_redact_entropy, value)
    return value


def redact_obj(value: Any) -> Any:
    """Recursively apply redact_text to JSON-like data without mutating the input."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {key: redact_obj(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact_obj(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_obj(item) for item in value)
    return value


def scan_injection(value: Any) -> list[str]:
    """Return matched prompt-injection snippets from untrusted DOM/console data."""
    if value is None:
        return []
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    found: list[str] = []
    seen: set[str] = set()
    for pattern in INJECTION_PATTERNS:
        for match in pattern.finditer(text):
            start = max(0, match.start() - 30)
            snippet = text[start : match.end() + 90].replace("\n", " ").strip()
            snippet = redact_text(snippet)[:200]
            key = snippet.lower()
            if key not in seen:
                seen.add(key)
                found.append(snippet)
            if len(found) >= 10:
                return found
    return found


def count_redactions(value: Any) -> int:
    """Count secret/PII redaction markers produced while sanitizing a payload."""
    if isinstance(value, str):
        return redact_text(value).count("[REDACTED")
    if isinstance(value, dict):
        return sum(count_redactions(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return sum(count_redactions(item) for item in value)
    return 0


def sanitize_model(model: Any) -> Any:
    """Deep-copy and redact a Pydantic model before persistence or LLM use."""
    if model is None or not hasattr(model, "model_dump") or not hasattr(model, "model_validate"):
        return redact_obj(model)
    return type(model).model_validate(redact_obj(model.model_dump(mode="json")))


def wrap_untrusted(data: Any, *, already_serialized: bool = False) -> str:
    """Wrap untrusted page content in XML delimiters that cannot be closed early."""
    if already_serialized:
        text = str(data)
    elif isinstance(data, str):
        text = data
    else:
        text = json.dumps(redact_obj(data), ensure_ascii=False, default=str)
    safe = re.sub(r"(?i)</?\s*untrusted_page_data\s*>", "", text)
    return f"{UNTRUSTED_OPEN}\n{safe}\n{UNTRUSTED_CLOSE}"


class RedactingFilter(logging.Filter):
    """Redact secrets/PII from log records before any handler emits them."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
            redacted = redact_text(message)
            if redacted != message:
                record.msg = redacted
                record.args = ()
        except Exception:  # noqa: BLE001 - logging must never fail
            pass
        return True


def install_log_redaction() -> None:
    """Attach the redacting filter to root handlers and Zentriq/uvicorn loggers."""
    filt = RedactingFilter()
    root = logging.getLogger()
    for handler in list(root.handlers):
        if not any(isinstance(f, RedactingFilter) for f in handler.filters):
            handler.addFilter(filt)
    for name in ("zentriq", "uvicorn", "uvicorn.access", "uvicorn.error", "mcp"):
        logger = logging.getLogger(name)
        if not any(isinstance(f, RedactingFilter) for f in logger.filters):
            logger.addFilter(filt)
