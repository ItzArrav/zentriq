from __future__ import annotations

from zentriq.graph import route_after_execute, route_after_heal


def _state(**overrides):
    base = {"queue": [1, 2, 3], "current_idx": 0, "heal_attempts": 0, "last_error": ""}
    base.update(overrides)
    return base


def test_routes_to_heal_on_first_locator_failure():
    assert route_after_execute(_state(last_error="TargetNotFound")) == "heal"


def test_routes_to_report_when_queue_is_done():
    assert route_after_execute(_state(current_idx=3)) == "report"


def test_routes_to_next_case():
    assert route_after_execute(_state(current_idx=1)) == "execute"


def test_never_heals_twice():
    # A second failure is finalised inside the execute node, so the router must
    # not send it back to the healer even if an error leaked into state.
    assert route_after_execute(_state(current_idx=1, heal_attempts=1, last_error="boom")) == "execute"


def test_heal_routes_back_to_execute():
    assert route_after_heal(_state(current_idx=1, heal_attempts=1)) == "execute"


def test_heal_finishes_when_queue_is_done():
    assert route_after_heal(_state(current_idx=3)) == "report"
