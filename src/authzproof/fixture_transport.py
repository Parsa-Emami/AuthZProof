from __future__ import annotations

import re
from typing import Any

MAX_CASES = 100
MAX_DELAY_MS = 60000
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")
FAULTS = frozenset({"timeout", "connection_error", "cancelled"})


class FixtureError(ValueError):
    pass


def _integer(value: Any, low: int, high: int) -> int:
    if type(value) is not int or not low <= value <= high:
        raise FixtureError("invalid_integer_limit")
    return value


def _id(value: Any) -> str:
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise FixtureError("invalid_case_id")
    return value


def simulate(expected: dict[str, int], fixture: dict[str, Any], *,
             timeout_ms: int = 1000, budget_ms: int = 10000) -> dict[str, Any]:
    timeout_ms = _integer(timeout_ms, 1, MAX_DELAY_MS)
    budget_ms = _integer(budget_ms, 1, MAX_DELAY_MS)
    if not isinstance(expected, dict) or not 1 <= len(expected) <= MAX_CASES:
        raise FixtureError("invalid_case_count")
    for key, status in expected.items():
        _id(key)
        _integer(status, 100, 599)
    if not isinstance(fixture, dict) or set(fixture) != {"version", "outcomes"} or fixture["version"] != "1":
        raise FixtureError("invalid_fixture_contract")
    outcomes = fixture["outcomes"]
    if not isinstance(outcomes, list) or len(outcomes) > MAX_CASES:
        raise FixtureError("invalid_outcome_count")
    indexed = {}
    for row in outcomes:
        if not isinstance(row, dict) or set(row) != {"case_id", "status", "fault", "delay_ms"}:
            raise FixtureError("invalid_outcome_fields")
        key = _id(row["case_id"])
        if key not in expected or key in indexed:
            raise FixtureError("unknown_or_duplicate_case")
        status, fault = row["status"], row["fault"]
        if fault is None:
            _integer(status, 100, 599)
        elif not isinstance(fault, str) or fault not in FAULTS or status is not None:
            raise FixtureError("invalid_fault")
        indexed[key] = (status, fault, _integer(row["delay_ms"], 0, MAX_DELAY_MS))
    elapsed = 0
    stopped = None
    rows = []
    for key in sorted(expected):
        observed = None
        if stopped:
            reason = stopped
        elif key not in indexed:
            reason = "missing_fixture"
        else:
            status, fault, delay = indexed[key]
            remaining = budget_ms - elapsed
            spent = min(delay, timeout_ms, remaining)
            elapsed += spent
            if remaining == 0 or delay > remaining and remaining <= timeout_ms:
                reason = stopped = "budget_exhausted"
            elif delay > timeout_ms:
                reason = "timeout"
            elif fault is not None:
                reason = fault
                if fault == "cancelled":
                    stopped = "cancelled"
            else:
                observed = status
                reason = "matched" if status == expected[key] else "status_mismatch"
        rows.append({"case_id": key, "expected_status": expected[key], "observed_status": observed,
                     "reason": reason, "passed": reason == "matched"})
    passed = sum(row["passed"] for row in rows)
    return {"version": "1", "mode": "synthetic_fixture", "network_requests": False,
            "execution_authorized": False, "virtual_elapsed_ms": elapsed,
            "summary": {"total": len(rows), "passed": passed, "failed": len(rows) - passed},
            "results": rows}
