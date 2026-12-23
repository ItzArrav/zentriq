"""Non-browser product runners: API contract checks and voice/chat turns."""

from __future__ import annotations

import json
import time

import httpx

from .schemas import TestCase, TestPlan


def _api_case(idx: int, base: str, spec: dict) -> TestCase:
    method = str(spec.get("method") or "GET").upper()
    path = str(spec.get("path") or spec.get("url") or "/")
    full = path if path.startswith("http") else base.rstrip("/") + "/" + path.lstrip("/")
    expected = int(spec.get("expected_status") or 200)
    max_ms = int(spec.get("max_ms") or 3000)
    payload = {
        "method": method,
        "headers": spec.get("headers") or {},
        "body": spec.get("body"),
        "expected_status": expected,
        "max_ms": max_ms,
    }
    return TestCase(
        id=f"API-{idx:03d}",
        priority="P0" if expected < 400 else "P1",
        category="API/Network",
        technique="Contract · status · latency",
        role_or_state="service",
        title=f"{method} {path} → HTTP {expected}",
        preconditions="Endpoint reachable from the runner.",
        test_data=json.dumps(payload),
        steps=[f"Send {method} {full}", f"Assert HTTP {expected}", f"Assert latency ≤ {max_ms}ms"],
        action_type="api_request",
        locator_strategy="url",
        target_locator=full,
        expected_result=f"HTTP {expected} within {max_ms}ms",
        automation_notes="Executed with httpx.",
    )


def build_api_plan(url: str, config: dict) -> TestPlan:
    endpoints = config.get("endpoints") or [{"method": "GET", "path": "/", "expected_status": 200}]
    cases = [_api_case(i, url, ep) for i, ep in enumerate(endpoints[:25], start=1)]
    return TestPlan(
        product="api",
        target_url=url,
        role_or_state="service",
        application_summary=f"API contract checks across {len(cases)} endpoint(s).",
        risk_areas=["Status contract", "Auth handling", "Latency"],
        test_cases=cases,
    )


async def execute_api(plan: TestPlan, headers: dict[str, str] | None = None) -> TestPlan:
    async with httpx.AsyncClient(timeout=25.0, follow_redirects=True) as client:
        for tc in plan.test_cases:
            spec = json.loads(tc.test_data)
            started = time.perf_counter()
            try:
                merged = {**(headers or {}), **(spec.get("headers") or {})}
                resp = await client.request(
                    spec["method"],
                    tc.target_locator,
                    headers=merged,
                    json=spec.get("body"),
                )
                ms = (time.perf_counter() - started) * 1000
                ok = resp.status_code == spec["expected_status"] and ms <= spec["max_ms"]
                tc.status = "PASS" if ok else "FAIL"
                tc.actual_result = (
                    f"HTTP {resp.status_code} in {ms:.0f}ms "
                    f"(expected {spec['expected_status']}, ≤{spec['max_ms']}ms, body {len(resp.text)}B)"
                )
            except Exception as exc:  # noqa: BLE001
                tc.status = "FAIL"
                tc.actual_result = f"{type(exc).__name__}: {exc}"
    return plan


def _voice_case(idx: int, turn: dict) -> TestCase:
    utterance = str(turn.get("user_utterance") or turn.get("message") or "").strip()
    keyword = str(turn.get("expected_intent_keyword") or "").strip()
    max_ms = int(turn.get("max_ms") or 4000)
    payload = {"utterance": utterance, "expected_keyword": keyword, "max_ms": max_ms}
    return TestCase(
        id=f"VOC-{idx:03d}",
        priority="P1",
        category="Voice/Conversational",
        technique="Turn-taking · intent · latency",
        role_or_state="service",
        title=f"Voice turn {idx}: '{utterance[:50]}'",
        preconditions="Conversational endpoint accepts JSON {message, channel}.",
        test_data=json.dumps(payload),
        steps=[f"POST '{utterance}'", "Assert HTTP < 400", "Assert reply contains the intent keyword", f"Assert latency ≤ {max_ms}ms"],
        action_type="voice_turn",
        locator_strategy="url",
        target_locator="",
        expected_result=f"HTTP < 400, reply contains '{keyword or 'a valid answer'}', within {max_ms}ms",
        automation_notes="HTTP transcript check; telephony is out of scope.",
    )


def build_voice_plan(url: str, config: dict) -> TestPlan:
    turns = config.get("turns") or [{"user_utterance": "Hello", "expected_intent_keyword": ""}]
    cases = [_voice_case(i, t) for i, t in enumerate(turns[:20], start=1)]
    for tc in cases:
        tc.target_locator = url
    return TestPlan(
        product="voice",
        target_url=url,
        role_or_state="service",
        application_summary=f"Conversational checks across {len(cases)} turn(s) on an HTTP endpoint.",
        risk_areas=["Intent accuracy", "Fallback handling", "Response latency"],
        test_cases=cases,
    )


async def execute_voice(plan: TestPlan, headers: dict[str, str] | None = None) -> TestPlan:
    async with httpx.AsyncClient(timeout=30.0) as client:
        for tc in plan.test_cases:
            spec = json.loads(tc.test_data)
            started = time.perf_counter()
            try:
                resp = await client.post(
                    tc.target_locator,
                    headers=headers or {},
                    json={"message": spec["utterance"], "channel": "voice"},
                )
                ms = (time.perf_counter() - started) * 1000
                body = resp.text
                keyword_ok = not spec["expected_keyword"] or spec["expected_keyword"].lower() in body.lower()
                ok = resp.status_code < 400 and keyword_ok and ms <= spec["max_ms"]
                tc.status = "PASS" if ok else "FAIL"
                tc.actual_result = (
                    f"HTTP {resp.status_code} in {ms:.0f}ms | reply: {body[:160]!r}"
                )
            except Exception as exc:  # noqa: BLE001
                tc.status = "FAIL"
                tc.actual_result = f"{type(exc).__name__}: {exc}"
    return plan


async def execute_voice_audio(
    plan: TestPlan, headers: dict[str, str] | None = None, config: dict | None = None
) -> TestPlan:
    """Voice turns as real audio: edge-tts -> multipart POST -> Whisper transcript."""
    from .audio import audio_mime, synthesize, transcribe

    config = config or {}
    voice = str(config.get("voice") or "") or None
    async with httpx.AsyncClient(timeout=90.0) as client:
        for tc in plan.test_cases:
            spec = json.loads(tc.test_data)
            started = time.perf_counter()
            try:
                audio = await synthesize(spec["utterance"], voice)
                mime = audio_mime(audio)
                suffix = "wav" if mime == "audio/wav" else "mp3"
                resp = await client.post(
                    tc.target_locator,
                    headers=headers or {},
                    files={"file": (f"turn.{suffix}", audio, mime)},
                    data={"channel": "voice"},
                )
                ms = (time.perf_counter() - started) * 1000
                content_type = resp.headers.get("content-type", "")
                transcript = None
                if "audio" in content_type:
                    transcript = await transcribe(resp.content)
                    body = transcript or "[audio reply; set GROQ_API_KEY for STT]"
                else:
                    body = resp.text

                keyword_ok = (
                    not spec["expected_keyword"]
                    or (transcript is not None and spec["expected_keyword"].lower() in transcript.lower())
                    or (transcript is None and spec["expected_keyword"].lower() in body.lower())
                )
                if "audio" in content_type and transcript is None:
                    tc.status = "BLOCKED"
                    tc.actual_result = (
                        f"Audio reply ({len(resp.content)} bytes) in {ms:.0f}ms; "
                        "STT not configured (GROQ_API_KEY)."
                    )
                else:
                    ok = resp.status_code < 400 and keyword_ok and ms <= spec["max_ms"]
                    tc.status = "PASS" if ok else "FAIL"
                    tc.actual_result = (
                        f"HTTP {resp.status_code} in {ms:.0f}ms | "
                        f"audio {len(audio)} bytes | transcript: {body[:160]!r}"
                    )
            except Exception as exc:  # noqa: BLE001
                tc.status = "FAIL"
                tc.actual_result = f"{type(exc).__name__}: {exc}"
    return plan
