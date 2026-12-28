from __future__ import annotations

import os
import socket
import tempfile
from urllib.parse import quote, urlparse

# Configure an isolated test database BEFORE any zentriq module is imported
# (zentriq.db builds its async engine at import time). A hard name guard keeps
# a mistyped override from ever touching the development or production DB.
_test_database_url = os.environ.get("ZENTRIQ_TEST_DATABASE_URL")
if not _test_database_url:
    try:
        with socket.create_connection(("db", 5432), timeout=0.3):
            _db_host = "db"
    except OSError:
        _db_host = "localhost"
    _password = quote(os.environ.get("POSTGRES_PASSWORD", "zentriq"), safe="")
    _test_database_url = f"postgresql+asyncpg://zentriq:{_password}@{_db_host}:5432/zentriq_test"
_db_name = urlparse(_test_database_url).path.lstrip("/")
if "test" not in _db_name or _db_name == "zentriq":
    raise RuntimeError("Refusing to run tests against a non-test database")
os.environ["DATABASE_URL"] = _test_database_url
os.environ["ZENTRIQ_ADMIN_TOKEN"] = "test-admin-token"
os.environ["ZENTRIQ_RATE_LIMIT_PER_MINUTE"] = "100000"
os.environ["ZENTRIQ_RATE_LIMIT_RUNS_PER_MINUTE"] = "100000"
os.environ["ZENTRIQ_RATE_LIMIT_MCP_PER_MINUTE"] = "100000"
os.environ["ZENTRIQ_TRUST_PROXY_HEADERS"] = "true"
os.environ["ZENTRIQ_UNLIMITED_EMAILS"] = ""
os.environ.setdefault("ZENTRIQ_DATA_DIR", tempfile.mkdtemp(prefix="zentriq-api-test-"))

import pytest  # noqa: E402


@pytest.fixture()
def snapshot() -> dict:
    return {
        "url": "https://staging.example.com/login",
        "title": "Acme — Sign in",
        "load_ms": 812,
        "elements": [
            {"idx": 0, "tag": "input", "role": "", "type": "email", "name": "Email", "label": "",
             "text": "", "href": "", "test_id": "", "element_id": "email", "placeholder": "you@company.com",
             "disabled": False, "required": True, "maxlength": ""},
            {"idx": 1, "tag": "input", "role": "", "type": "password", "name": "Password", "label": "",
             "text": "", "href": "", "test_id": "", "element_id": "pwd", "placeholder": "Password",
             "disabled": False, "required": True, "maxlength": ""},
            {"idx": 2, "tag": "button", "role": "", "type": "submit", "name": "Sign in", "label": "",
             "text": "Sign in", "href": "", "test_id": "login-submit", "element_id": "submit",
             "placeholder": "", "disabled": False, "required": False, "maxlength": ""},
            {"idx": 3, "tag": "a", "role": "", "type": "", "name": "Forgot password", "label": "",
             "text": "Forgot password", "href": "/forgot", "test_id": "", "element_id": "",
             "placeholder": "", "disabled": False, "required": False, "maxlength": ""},
        ],
        "console_errors": ["Failed to load resource: 401"],
        "page_errors": [],
        "failed_requests": ["401 https://staging.example.com/api/session"],
        "server_errors": [],
        "a11y": {
            "interactive_count": 4,
            "unnamed_controls": 1,
            "unnamed_samples": ["input"],
            "duplicate_names": [],
            "h1_count": 1,
            "images_missing_alt": 0,
            "has_viewport_meta": True,
            "has_skip_link": False,
            "testid_coverage": 25,
        },
    }
