from __future__ import annotations

import hashlib
import json
import re
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from .input import InputError, exact_fields

MAX_CASES = 100
MAX_REQUESTS = 100
MAX_CONCURRENCY = 4
MAX_TTL = timedelta(hours=24)
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")
DIGEST = re.compile(r"[0-9a-f]{64}")
ORIGIN = re.compile(r"https?://(?:127\.0\.0\.1|\[::1\]):([1-9][0-9]{0,4})")
SEGMENT = re.compile(r"(?:[A-Za-z0-9_~.-]+|\{[A-Za-z_][A-Za-z0-9_.-]*\})")
METHODS = frozenset({"GET", "HEAD"})
FIELDS = {"version", "approval_id", "approved", "revoked", "purpose", "issued_at",
          "expires_at", "plan_digest", "target_origin", "routes", "case_ids",
          "max_requests", "max_concurrency", "mode", "dns", "redirects", "proxy"}


class ScopeError(InputError):
    pass


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True, allow_nan=False).encode("ascii")).hexdigest()


def _id(value: Any) -> str:
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ScopeError("invalid_identifier")
    return value


def _bounded(value: Any, maximum: int) -> int:
    if type(value) is not int or not 1 <= value <= maximum:
        raise ScopeError("invalid_budget")
    return value


def _timestamp(value: Any) -> datetime:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ScopeError("invalid_utc_timestamp")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise ScopeError("invalid_utc_timestamp") from exc


def validate_origin(value: Any) -> str:
    match = ORIGIN.fullmatch(value) if isinstance(value, str) else None
    if not match or int(match[1]) > 65535:
        raise ScopeError("target_not_canonical_loopback_origin")
    return value


def _route(method: Any, path: Any) -> None:
    if not isinstance(method, str) or method not in METHODS:
        raise ScopeError("method_not_read_only")
    if not isinstance(path, str) or not path.startswith("/") or len(path) > 1024:
        raise ScopeError("invalid_route_template")
    if path == "/":
        return
    if any(part in (".", "..") or not SEGMENT.fullmatch(part) for part in path[1:].split("/")):
        raise ScopeError("invalid_route_template")


def scope_plan(report: dict[str, Any], operations: dict[str, Any]) -> dict[str, Any]:
    eligible, excluded = [], []
    for row in report["rows"]:
        op = operations[row["operation_id"]]
        try:
            if row["state"] not in ("allow", "deny"):
                raise ScopeError("unresolved_expectation")
            _route(op["method"], op["path"])
        except ScopeError as exc:
            excluded.append({"case_id": row["case_id"], "reason": str(exc)})
            continue
        eligible.append({"case_id": row["case_id"], "operation_id": row["operation_id"],
                         "method": op["method"], "path": op["path"]})
    binding = {"operations": operations, "rows": report["rows"], "policy": report["policy"],
               "excluded_operations": report["excluded_operation_ids"],
               "expectation_digest": report["expectation_digest"]}
    return {"version": "1", "plan_digest": digest(binding), "eligible": sorted(eligible, key=lambda r: r["case_id"]),
            "excluded": sorted(excluded, key=lambda r: r["case_id"]),
            "dry_run": True, "network_requests": False, "execution_authorized": False}


def _parent_identity(stop_file: Path) -> tuple[int, int]:
    try:
        info = stop_file.parent.stat()
    except OSError as exc:
        raise ScopeError("stop_file_parent_unavailable") from exc
    if not stat.S_ISDIR(info.st_mode):
        raise ScopeError("stop_file_parent_unavailable")
    return info.st_dev, info.st_ino


def _active(issued: datetime, expires: datetime, now: datetime, stop_file: Path,
            parent_identity: tuple[int, int]) -> None:
    if now.tzinfo is None or not issued <= now < expires:
        raise ScopeError("approval_not_current")
    if _parent_identity(stop_file) != parent_identity:
        raise ScopeError("stop_file_parent_changed")
    try:
        stop_file.lstat()
    except FileNotFoundError:
        if _parent_identity(stop_file) != parent_identity:
            raise ScopeError("stop_file_parent_changed")
        return
    except OSError as exc:
        raise ScopeError("stop_file_unavailable") from exc
    raise ScopeError("emergency_stop_present")


def check_scope(manifest: dict[str, Any], plan: dict[str, Any], *, confirm: str | None,
                stop_file: Path, clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
                manifest_loader: Callable[[], dict[str, Any]] | None = None) -> dict[str, Any]:
    exact_fields(manifest, FIELDS, "scope manifest")
    if manifest["version"] != "1" or manifest["purpose"] != "synthetic-local-lab":
        raise ScopeError("unsupported_manifest_contract")
    approval_id = _id(manifest["approval_id"])
    if manifest["approved"] is not True or manifest["revoked"] is not False:
        raise ScopeError("approval_missing_or_revoked")
    if manifest["mode"] != "dry-run" or any(manifest[k] is not False for k in ("dns", "redirects", "proxy")):
        raise ScopeError("unsafe_mode_or_transport_option")
    validate_origin(manifest["target_origin"])
    issued, expires = _timestamp(manifest["issued_at"]), _timestamp(manifest["expires_at"])
    if not timedelta(0) < expires - issued <= MAX_TTL:
        raise ScopeError("invalid_approval_ttl")
    stop_file = stop_file.absolute()
    parent_identity = _parent_identity(stop_file)
    initial_time = clock()
    _active(issued, expires, initial_time, stop_file, parent_identity)
    if not isinstance(manifest["plan_digest"], str) or not DIGEST.fullmatch(manifest["plan_digest"]) or manifest["plan_digest"] != plan["plan_digest"]:
        raise ScopeError("plan_digest_mismatch")
    limit = _bounded(manifest["max_requests"], MAX_REQUESTS)
    concurrency = _bounded(manifest["max_concurrency"], MAX_CONCURRENCY)
    ids = manifest["case_ids"]
    if not isinstance(ids, list) or not 1 <= len(ids) <= min(limit, MAX_CASES):
        raise ScopeError("case_budget_exceeded")
    ids = [_id(value) for value in ids]
    if len(set(ids)) != len(ids):
        raise ScopeError("duplicate_case_id")
    eligible = {r["case_id"]: r for r in plan["eligible"]}
    if not set(ids) <= eligible.keys():
        raise ScopeError("case_not_eligible")
    routes = manifest["routes"]
    if not isinstance(routes, list) or not 1 <= len(routes) <= MAX_CASES:
        raise ScopeError("invalid_route_count")
    approved_routes = {}
    for row in routes:
        exact_fields(row, {"operation_id", "method", "path"}, "approved route")
        op = _id(row["operation_id"])
        _route(row["method"], row["path"])
        if op in approved_routes:
            raise ScopeError("duplicate_approved_operation")
        approved_routes[op] = (row["method"], row["path"])
    required = {eligible[c]["operation_id"]: (eligible[c]["method"], eligible[c]["path"]) for c in ids}
    if approved_routes != required:
        raise ScopeError("route_allowlist_mismatch")
    manifest_digest = digest(manifest)
    last_time = initial_time

    def recheck() -> None:
        nonlocal last_time
        now = clock()
        _active(issued, expires, now, stop_file, parent_identity)
        if now < last_time:
            raise ScopeError("approval_clock_reversed")
        last_time = now
        try:
            current = manifest if manifest_loader is None else manifest_loader()
            current_digest = digest(current)
        except (InputError, OSError, TypeError, ValueError, RecursionError) as exc:
            raise ScopeError("manifest_reload_failed") from exc
        if current_digest != manifest_digest:
            raise ScopeError("manifest_changed_during_review")

    result = {"version": "1", "approval_id": approval_id, "manifest_digest": manifest_digest,
              "plan_digest": plan["plan_digest"], "dry_run": True, "network_requests": False,
              "execution_authorized": False, "selected_cases": len(ids), "request_budget": limit,
              "declared_concurrency_cap": concurrency, "simulated_concurrency": 1,
              "dns": False, "redirects": False, "proxy": False, "audit": []}
    if confirm is None:
        recheck()
        result["decision"] = "review_only"
        return result
    if not isinstance(confirm, str) or not DIGEST.fullmatch(confirm) or confirm != manifest_digest:
        raise ScopeError("explicit_manifest_confirmation_mismatch")
    for index, case_id in enumerate(sorted(ids), 1):
        recheck()
        result["audit"].append({"sequence": index, "case_id": case_id, "event": "dry_run_scope_match"})
    recheck()
    result["decision"] = "dry_run_pass"
    return result
