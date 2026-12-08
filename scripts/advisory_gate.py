"""Compare private inventory and pip-audit JSON; never query or authorize release."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024
MAX_COMPONENTS = 200
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
SCOPES = ("core", "yaml", "test", "build")


class EvidenceError(ValueError):
    pass


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise EvidenceError("duplicate_json_key")
        result[key] = value
    return result


def read(path):
    if path.is_symlink() or not path.is_file():
        raise EvidenceError("not_regular_file")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if not 0 < len(data) <= MAX_BYTES:
        raise EvidenceError("evidence_size_limit")
    return json.loads(data.decode("utf-8"), object_pairs_hook=pairs)


def name(value):
    if not isinstance(value, str) or not NAME.fullmatch(value) or len(value) > 200:
        raise EvidenceError("invalid_package_name")
    return re.sub(r"[-_.]+", "-", value).lower()


def version(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 120:
        raise EvidenceError("invalid_package_version")
    return value


def evaluate(inventory, audit, scope):
    if scope not in SCOPES or not isinstance(inventory, dict) or type(inventory.get("version")) is not int or inventory["version"] != 1:
        raise EvidenceError("invalid_inventory")
    try:
        components = inventory["scopes"][scope]["components"]
    except (KeyError, TypeError) as exc:
        raise EvidenceError("missing_inventory_scope") from exc
    if not isinstance(components, list) or len(components) > MAX_COMPONENTS:
        raise EvidenceError("invalid_components")
    expected = {}
    missing_license = 0
    for item in components:
        if not isinstance(item, dict):
            raise EvidenceError("invalid_component")
        key = name(item.get("name"))
        if key in expected:
            raise EvidenceError("duplicate_inventory_component")
        expected[key] = version(item.get("version"))
        if not (item.get("license_expression") or item.get("legacy_license")) or not item.get("license_files"):
            missing_license += 1
    if not isinstance(audit, dict) or not isinstance(audit.get("dependencies"), list) or audit.get("fixes", []) != []:
        raise EvidenceError("invalid_or_fixing_advisory_report")
    rows = audit["dependencies"]
    if len(rows) > MAX_COMPONENTS:
        raise EvidenceError("advisory_component_limit")
    observed = {}
    skipped, vulnerabilities = 0, 0
    for item in rows:
        if not isinstance(item, dict):
            raise EvidenceError("invalid_advisory_component")
        key = name(item.get("name"))
        if key in observed:
            raise EvidenceError("duplicate_advisory_component")
        if "skip_reason" in item:
            skipped += 1
            observed[key] = None
            continue
        observed[key] = version(item.get("version"))
        vulns = item.get("vulns")
        if not isinstance(vulns, list) or any(not isinstance(v, dict) or not isinstance(v.get("id"), str) or not v["id"].strip() for v in vulns):
            raise EvidenceError("invalid_vulnerability_list")
        vulnerabilities += len(vulns)
    missing = len(expected.keys() - observed.keys())
    extra = len(observed.keys() - expected.keys())
    mismatch = sum(observed[k] is not None and observed[k] != expected[k]
                   for k in expected.keys() & observed.keys())
    return {"version": 1, "scope": scope, "expected_components": len(expected),
            "reported_components": len(observed), "missing_components": missing,
            "unexpected_components": extra, "version_mismatches": mismatch,
            "skipped_components": skipped, "reported_vulnerabilities": vulnerabilities,
            "components_missing_license_evidence": missing_license,
            "structural_pass": not (missing or extra or mismatch or skipped or vulnerabilities or missing_license),
            "public_release_authorized": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--audit", required=True, type=Path)
    parser.add_argument("--scope", choices=SCOPES, required=True)
    args = parser.parse_args(argv)
    try:
        result = evaluate(read(args.inventory), read(args.audit), args.scope)
    except (EvidenceError, OSError, ValueError, TypeError, RecursionError) as exc:
        print(json.dumps({"structural_pass": False, "public_release_authorized": False,
                          "error": str(exc) if isinstance(exc, EvidenceError) else type(exc).__name__}))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["structural_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
