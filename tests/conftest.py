from __future__ import annotations

import pytest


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
