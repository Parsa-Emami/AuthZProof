"""Deterministic, strictly offline authorization response regression checks.

No HTTP clients or outbound networking are provided by this module.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

METHODS = frozenset({"get", "put", "post", "delete", "patch", "head", "options", "trace"})
IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
TEST_TYPES = frozenset({"AUTHN", "BOLA", "BFLA", "SCOPE", "TENANT", "MASS_ASSIGNMENT", "REPLAY", "OTHER"})
MAX_BYTES = 2 * 1024 * 1024
MAX_CASES = 10000


class InputError(ValueError):
    """An input is invalid or would make a verification misleading."""


def read_json(path: str | Path) -> dict[str, Any]:
    file_path = Path(path)
    try:
        if file_path.stat().st_size > MAX_BYTES:
            raise InputError(f"JSON input exceeds {MAX_BYTES} bytes: {file_path.name}")
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise InputError(f"Cannot read JSON input {file_path.name}: {type(exc).__name__}") from exc
    if not isinstance(data, dict):
        raise InputError(f"Expected a JSON object: {file_path.name}")
    return data


def _identifier(value: Any, label: str) -> str:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise InputError(f"{label} must be a safe, nonempty identifier of at most 80 characters")
    return value


def _tenant(value: Any, label: str) -> str:
    # Opaque identifiers only; never include tokens, hostnames, or human PII in fixtures.
    return _identifier(value, label)


def operations_from_spec(spec: dict[str, Any]) -> dict[str, dict[str, str]]:
    version = spec.get("openapi")
    if not isinstance(version, str) or not version.startswith("3.1."):
        raise InputError("OpenAPI JSON 3.1.x is required for the v0.1 offline CLI")
    paths = spec.get("paths")
    if not isinstance(paths, dict) or not paths:
        raise InputError("OpenAPI 'paths' must be a nonempty object")
    operations: dict[str, dict[str, str]] = {}
    for path, path_item in paths.items():
        if not isinstance(path, str) or not path.startswith("/") or not isinstance(path_item, dict):
            raise InputError("Each OpenAPI path must begin with '/' and map to an object")
        for method, entry in path_item.items():
            if method not in METHODS:
                continue
            if not isinstance(entry, dict):
                raise InputError(f"Operation {method.upper()} {path} must be an object")
            operation_id = _identifier(entry.get("operationId"), "operationId")
            if operation_id in operations:
                raise InputError(f"Duplicate OpenAPI operationId: {operation_id}")
            operations[operation_id] = {"method": method.upper(), "path": path}
    if not operations:
        raise InputError("No operations with operationId found")
    return operations


def policy_cases(policy: dict[str, Any], operations: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    if policy.get("version") != "1":
        raise InputError("Policy version must equal '1'")
    cases = policy.get("cases")
    if not isinstance(cases, list) or not 1 <= len(cases) <= MAX_CASES:
        raise InputError(f"Policy 'cases' must contain 1 to {MAX_CASES} entries")
    checked = []
    seen = set()
    for item in cases:
        if not isinstance(item, dict):
            raise InputError("Each policy case must be a JSON object")
        case_id = _identifier(item.get("id"), "case.id")
        if case_id in seen:
            raise InputError(f"Duplicate case ID: {case_id}")
        seen.add(case_id)
        operation_id = _identifier(item.get("operation_id"), "operation_id")
        if operation_id not in operations:
            raise InputError(f"Unknown operation_id in case {case_id}: {operation_id}")
        actor = item.get("actor")
        if not isinstance(actor, dict):
            raise InputError(f"Missing actor in case {case_id}")
        role = _identifier(actor.get("role"), "actor.role")
        actor_tenant = _tenant(actor.get("tenant_id"), "actor.tenant_id")
        target_tenant = _tenant(item.get("target_tenant_id"), "target_tenant_id")
        kind = item.get("test_type")
        if kind not in TEST_TYPES:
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
    return checked


def validate_observations(data: dict[str, Any], cases: list[dict[str, Any]]) -> dict[str, int]:
    if data.get("version") != "1":
        raise InputError("Observations version must equal '1'")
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
                "name": "AuthZProof", "version": "0.1.0",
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
        safe_path = op["path"].replace("|", "\\|").replace("\n", " ").replace("\r", " ")
        lines.append(f"| {case['id']} | {op['method']} | `{safe_path}` | {case['actor_role']} | {case['actor_tenant_id']} | {case['target_tenant_id']} | {case['test_type']} | {case['expected_status']} |")
    lines.extend(["", "This plan does NOT send HTTP requests. Use only synthetic identifiers; no credentials or personally identifying data.", ""])
    return "\n".join(lines)
