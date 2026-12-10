"""Stripe / Razorpay test-mode checkout plus webhook signature verification."""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Literal

import httpx

from .config import get_settings
from .models import Workspace

PLAN_LIMITS = {"starter": 50, "pro": 200, "agency": 1000}
PLAN_PRICES_INR = {"starter": 149900, "pro": 499900, "agency": 1499900}


def stripe_enabled() -> bool:
    s = get_settings()
    return bool(s.stripe_secret_key and (s.stripe_price_starter or s.stripe_price_pro))


def razorpay_enabled() -> bool:
    s = get_settings()
    return bool(s.razorpay_key_id and s.razorpay_key_secret)


def stripe_test_mode() -> bool:
    return get_settings().stripe_secret_key.startswith("sk_test_")


def razorpay_test_mode() -> bool:
    return get_settings().razorpay_key_id.startswith("rzp_test_")


def _stripe_price(plan: str) -> str:
    s = get_settings()
    return {
        "starter": s.stripe_price_starter,
        "pro": s.stripe_price_pro,
        "agency": s.stripe_price_agency,
    }.get(plan, "")


async def stripe_checkout(workspace: Workspace, plan: str) -> str:
    s = get_settings()
    price = _stripe_price(plan)
    if not price:
        raise ValueError(f"No Stripe price configured for plan '{plan}'")
    base = s.public_base_url.rstrip("/")
    form = {
        "mode": "payment",
        "success_url": f"{base}/app?billing=success",
        "cancel_url": f"{base}/app?billing=cancelled",
        "line_items[0][price]": price,
        "line_items[0][quantity]": "1",
        "client_reference_id": str(workspace.id),
        "metadata[workspace_id]": str(workspace.id),
        "metadata[plan]": plan,
        "allow_promotion_codes": "true",
    }
    async with httpx.AsyncClient(timeout=25.0) as client:
        response = await client.post(
            "https://api.stripe.com/v1/checkout/sessions",
            auth=(s.stripe_secret_key, ""),
            data=form,
        )
    if response.status_code >= 400:
        raise ValueError(f"Stripe: {response.text[:300]}")
    url = response.json().get("url")
    if not url:
        raise ValueError("Stripe did not return a checkout URL")
    return str(url)


async def razorpay_order(workspace: Workspace, plan: str) -> dict:
    s = get_settings()
    amount = PLAN_PRICES_INR.get(plan)
    if not amount:
        raise ValueError(f"Unknown plan '{plan}'")
    async with httpx.AsyncClient(timeout=25.0) as client:
        response = await client.post(
            "https://api.razorpay.com/v1/orders",
            auth=(s.razorpay_key_id, s.razorpay_key_secret),
            json={
                "amount": amount,
                "currency": "INR",
                "receipt": f"zentriq-{workspace.id}-{int(time.time())}",
                "notes": {"workspace_id": str(workspace.id), "plan": plan},
            },
        )
    if response.status_code >= 400:
        raise ValueError(f"Razorpay: {response.text[:300]}")
    data = response.json()
    return {
        "order_id": data.get("id"),
        "amount": data.get("amount"),
        "currency": data.get("currency", "INR"),
        "key_id": s.razorpay_key_id,
    }


def verify_stripe_signature(payload: bytes, header: str | None) -> bool:
    s = get_settings()
    if not s.stripe_webhook_secret or not header:
        return False
    parts = dict(
        part.split("=", 1) for part in header.split(",") if "=" in part
    )
    timestamp = parts.get("t")
    signature = parts.get("v1")
    if not timestamp or not signature:
        return False
    signed = f"{timestamp}.".encode() + payload
    expected = hmac.new(
        s.stripe_webhook_secret.encode(), signed, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_razorpay_signature(payload: bytes, signature: str | None) -> bool:
    s = get_settings()
    if not s.razorpay_webhook_secret or not signature:
        return False
    expected = hmac.new(
        s.razorpay_webhook_secret.encode(), payload, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def plan_from_event(event: dict, provider: Literal["stripe", "razorpay"]) -> tuple[str, str] | None:
    """Return (workspace_id, plan) from a verified webhook event, if it is a purchase."""
    if provider == "stripe":
        if event.get("type") != "checkout.session.completed":
            return None
        session = event.get("data", {}).get("object", {})
        metadata = session.get("metadata") or {}
        workspace_id = metadata.get("workspace_id") or session.get("client_reference_id")
        plan = metadata.get("plan")
        if workspace_id and plan in PLAN_LIMITS:
            return str(workspace_id), str(plan)
        return None
    event_name = event.get("event")
    if event_name not in ("payment.captured", "order.paid"):
        return None
    entity = (event.get("payload", {}).get("payment", {}) or {}).get("entity", {})
    notes = entity.get("notes") or {}
    workspace_id = notes.get("workspace_id")
    plan = notes.get("plan")
    if workspace_id and plan in PLAN_LIMITS:
        return str(workspace_id), str(plan)
    return None
