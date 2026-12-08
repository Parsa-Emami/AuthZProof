"""Deterministic, strictly offline authorization response regression checks.

No HTTP clients or outbound networking are provided by this module.
"""
from __future__ import annotations

import html
import re
from typing import Any

from . import __version__
from .input import InputError, MAX_BYTES, exact_fields, read_json
from .contracts import require_version
from .openapi import operations_from_spec

IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
TEST_TYPES = frozenset({"AUTHN", "BOLA", "BFLA", "SCOPE", "TENANT", "MASS_ASSIGNMENT", "REPLAY", "OTHER"})
MAX_CASES = 10000


def _identifier(value: Any, label: str) -> str:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise InputError(f"{label} must be a safe, nonempty identifier of at most 80 characters")
    return value


def _tenant(value: Any, label: str) -> str:
    # Opaque identifiers only; never include tokens, hostnames, or human PII in fixtures.
    return _identifier(value, label)


def policy_cases(policy: dict[str, Any], operations: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    exact_fields(policy, {"version", "cases"}, "policy")
    require_version(policy, "policy")
    cases = policy.get("cases")
    if not isinstance(cases, list) or not 1 <= len(cases) <= MAX_CASES:
        raise InputError(f"Policy 'cases' must contain 1 to {MAX_CASES} entries")
    checked = []
    seen = set()
    for item in cases:
        exact_fields(item, {"id", "operation_id", "test_type", "actor", "target_tenant_id", "allowed", "expected_status"}, "policy case")
        case_id = _identifier(item.get("id"), "case.id")
        if case_id in seen:
            raise InputError(f"Duplicate case ID: {case_id}")
        seen.add(case_id)
        operation_id = _identifier(item.get("operation_id"), "operation_id")
        if operation_id not in operations:
            raise InputError(f"Unknown operation_id in case {case_id}: {operation_id}")
        actor = item.get("actor")
        exact_fields(actor, {"role", "tenant_id"}, "actor")
        role = _identifier(actor.get("role"), "actor.role")
        actor_tenant = _tenant(actor.get("tenant_id"), "actor.tenant_id")
        target_tenant = _tenant(item.get("target_tenant_id"), "target_tenant_id")
        kind = item.get("test_type")
        if not isinstance(kind, str) or kind not in TEST_TYPES:
            raise InputError(f"Unsupported test_type in case {case_id}")
        allowed = item.get("allowed")
        if type(allowed) is not bool:
            raise InputError(f"allowed must be a boolean in case {case_id}")
        expected = item.get("expected_status")
        if type(expected) is not int or not 100 <= expected <= 599:
            raise InputError(f"expected_status must be a valid HTTP code in case {case_id}")
        if allowed and not 200 <= expected <= 299:
            raise InputError(f"Allowed case {case_id} needs a 2xx expected status")
        if not allowed and expected not in (401, 403, 404):
            raise InputError(f"Denied case {case_id} needs 401, 403 or 404 expected status")
        checked.append({
            "id": case_id, "operation_id": operation_id, "test_type": kind,
            "actor_role": role, "actor_tenant_id": actor_tenant,
            "target_tenant_id": target_tenant, "allowed": allowed,
            "expected_status": expected,
        })
    return sorted(checked, key=lambda case: case['id'])


def validate_observations(data: dict[str, Any], cases: list[dict[str, Any]]) -> dict[str, int]:
    exact_fields(data, {"version", "observations"}, "observations document")
    require_version(data, "observations")
    rows = data.get("observations")
    if not isinstance(rows, list) or len(rows) > MAX_CASES:
        raise InputError("observations must be a list within the maximum case limit")
    known = {case["id"] for case in cases}
    out: dict[str, int] = {}
    for item in rows:
        if not isinstance(item, dict) or set(item) != {"case_id", "status"}:
            raise InputError("Each observation must contain ONLY 'case_id' and 'status'; never include response bodies, tokens or headers")
        case_id = _identifier(item["case_id"], "observation.case_id")
        if case_id not in known:
            raise InputError(f"Unknown observation case ID: {case_id}")
        if case_id in out:
            raise InputError(f"Duplicate observation case ID: {case_id}")
        status = item["status"]
        if type(status) is not int or not 100 <= status <= 599:
            raise InputError(f"Invalid HTTP status for case {case_id}")
        out[case_id] = status
    return out


def verify(cases: list[dict[str, Any]], observed: dict[str, int]) -> dict[str, Any]:
    results = []
    for case in cases:
        status = observed.get(case["id"])
        passed = status == case["expected_status"]
        results.append({
            "case_id": case["id"], "operation_id": case["operation_id"],
            "test_type": case["test_type"], "expected_status": case["expected_status"],
            "observed_status": status, "passed": passed,
            "reason": "matched" if passed else ("missing_observation" if status is None else "status_mismatch"),
        })
    return {
        "format_version": "1.0", "tool": "AuthZProof", "verification": "offline_http_status_only",
        "limitations": "A matching status does not prove absence of data leakage, BOLA, BFLA, CSRF or other vulnerabilities.",
        "summary": {"total": len(results), "passed": sum(row["passed"] for row in results), "failed": sum(not row["passed"] for row in results)},
        "results": results,
    }


def sarif(report: dict[str, Any]) -> dict[str, Any]:
    failures = [row for row in report["results"] if not row["passed"]]
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {
                "name": "AuthZProof", "version": __version__,
                "informationUri": "https://github.com/Parsa-Emami/AuthZProof",
                "rules": [
                    {"id": "AZP001", "name": "UnexpectedAuthorizationStatus", "shortDescription": {"text": "Unexpected authorization HTTP status"}},
                    {"id": "AZP002", "name": "MissingObservation", "shortDescription": {"text": "Missing authorization observation"}},
                ],
            }},
            "results": [{
                "ruleId": "AZP002" if row["observed_status"] is None else "AZP001",
                "level": "error",
                "message": {"text": f"Case {row['case_id']} expected HTTP {row['expected_status']}; observed {row['observed_status'] if row['observed_status'] is not None else 'missing'}."},
                "properties": {"case_id": row["case_id"], "operation_id": row["operation_id"], "verification": "offline_http_status_only"},
            } for row in failures],
        }],
    }


def markdown_plan(cases: list[dict[str, Any]], operations: dict[str, dict[str, str]]) -> str:
    lines = ["# Authorization Test Plan (offline)", "", "| Case | Method | Path | Role | Actor tenant | Target tenant | Intent | Expected |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for case in cases:
        op = operations[case["operation_id"]]
        # OpenAPI path is untrusted but may contain markdown control characters.
        safe_path = html.escape(op["path"], quote=True).replace("`", "&#96;").replace("|", "&#124;").replace("\\", "&#92;").replace("\n", " ").replace("\r", " ")
        lines.append(f"| {case['id']} | {op['method']} | `{safe_path}` | {case['actor_role']} | {case['actor_tenant_id']} | {case['target_tenant_id']} | {case['test_type']} | {case['expected_status']} |")
    lines.extend(["", "This plan does NOT send HTTP requests. Use only synthetic identifiers; no credentials or personally identifying data.", ""])
    return "\n".join(lines)
