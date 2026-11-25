from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from acceptance import AcceptanceError, git

SHA = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")
MAX_BYTES = 256 * 1024
MANUAL = (
    "history_secrets", "privacy_ip", "licenses_advisories", "artifacts_sbom",
    "independent_security", "hosted_ci", "merged_protected_main", "public_docs",
    "owner_approval",
)
PLATFORMS = {"linux": "Linux", "macos": "Darwin", "windows": "Windows"}
TESTS = {f"{name}_{mode}": (system, mode == "extras")
         for name, system in PLATFORMS.items() for mode in ("core", "extras")}
GATES = (*MANUAL, *TESTS)


class GateError(ValueError):
    pass


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise GateError("duplicate_json_key")
        result[key] = value
    return result


def read_document(path: Path):
    if path.is_symlink() or not path.is_file():
        raise GateError("evidence_not_regular_file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if not 0 < len(raw) <= MAX_BYTES:
        raise GateError("evidence_size_limit")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise GateError("invalid_json") from exc
    if not isinstance(data, dict):
        raise GateError("invalid_document")
    return raw, data


def exact(value, fields):
    if not isinstance(value, dict) or set(value) != set(fields):
        raise GateError("invalid_fields")


def valid_identity(commit, tree):
    if not isinstance(commit, str) or not SHA.fullmatch(commit) or not isinstance(tree, str) or not SHA.fullmatch(tree):
        raise GateError("invalid_git_identity")


def template(commit, tree):
    valid_identity(commit, tree)
    return {"version": 1, "commit": commit, "tree": tree,
            "checks": {name: {"status": "pending", "sha256": None} for name in GATES}}


def validate_time(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise GateError("invalid_review_time")
    try:
        when = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise GateError("invalid_review_time") from exc
    if when > datetime.now(timezone.utc):
        raise GateError("future_review_time")


def validate_proof(name, proof, commit, tree):
    if type(proof.get("version")) is not int or proof["version"] != 1 or proof.get("commit") != commit or proof.get("tree") != tree:
        raise GateError("proof_identity_mismatch")
    if name in MANUAL:
        exact(proof, ("version", "gate", "commit", "tree", "reviewer", "reviewed_at", "status", "summary"))
        if proof["gate"] != name or proof["status"] != "pass":
            raise GateError("manual_review_not_passed")
        for key, limit in (("reviewer", 120), ("summary", 4000)):
            if not isinstance(proof[key], str) or not proof[key].strip() or len(proof[key]) > limit:
                raise GateError("missing_review_details")
        validate_time(proof["reviewed_at"])
        return
    system, extras = TESTS[name]
    exact(proof, ("version", "commit", "tree", "utc", "python", "platform", "require_extras", "snapshot", "steps", "passed"))
    if (proof["platform"] != system or proof["require_extras"] is not extras or
            proof["snapshot"] != "git_archive" or proof["passed"] is not True or
            not isinstance(proof["python"], str) or not re.fullmatch(r"3\.(?:1[1-9]|[2-9][0-9])\.[0-9]+", proof["python"])):
        raise GateError("test_profile_mismatch")
    expected = ["optional_dependencies", "full_check"] if extras else ["full_check"]
    steps = proof["steps"]
    if not isinstance(steps, list) or len(steps) != len(expected):
        raise GateError("missing_test_steps")
    for step, label in zip(steps, expected):
        exact(step, ("name", "exit_code"))
        if step["name"] != label or type(step["exit_code"]) is not int or step["exit_code"] != 0:
            raise GateError("test_step_failed")
    try:
        when = datetime.fromisoformat(proof["utc"])
        if when.tzinfo is None or when > datetime.now(timezone.utc):
            raise GateError("invalid_test_time")
    except (TypeError, ValueError) as exc:
        raise GateError("invalid_test_time") from exc


def evaluate(manifest, evidence_dir: Path, commit: str, tree: str):
    valid_identity(commit, tree)
    exact(manifest, ("version", "commit", "tree", "checks"))
    if type(manifest["version"]) is not int or manifest["version"] != 1 or manifest["commit"] != commit or manifest["tree"] != tree:
        raise GateError("manifest_identity_mismatch")
    exact(manifest["checks"], GATES)
    rows = []
    for name in GATES:
        entry = manifest["checks"][name]
        exact(entry, ("status", "sha256"))
        state, digest = entry["status"], entry["sha256"]
        if state not in ("pending", "blocked", "pass"):
            raise GateError("invalid_gate_status")
        if state != "pass":
            if digest is not None:
                raise GateError("unexpected_pending_digest")
            rows.append({"gate": name, "state": state, "reason": "review_not_completed"})
            continue
        try:
            if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
                raise GateError("invalid_evidence_digest")
            raw, proof = read_document(evidence_dir / (name + ".json"))
            if hashlib.sha256(raw).hexdigest() != digest:
                raise GateError("evidence_digest_mismatch")
            validate_proof(name, proof, commit, tree)
        except (GateError, OSError) as exc:
            rows.append({"gate": name, "state": "blocked", "reason": str(exc) if isinstance(exc, GateError) else "evidence_unavailable"})
            continue
        rows.append({"gate": name, "state": "evidence_present", "reason": "structural_check_only"})
    count = sum(row["state"] == "evidence_present" for row in rows)
    return {"version": 1, "commit": commit, "tree": tree, "required": len(GATES),
            "evidence_present": count, "remaining": len(GATES) - count,
            "decision": "ready_for_manual_review" if count == len(GATES) else "no_go",
            "public_release_authorized": False, "checks": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate private alpha evidence, never publish")
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--commit", required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--template", action="store_true")
    mode.add_argument("--manifest", type=Path)
    args = parser.parse_args(argv)
    try:
        if not SHA.fullmatch(args.commit) or git(args.repo, "rev-parse", "--verify", args.commit + "^{commit}") != args.commit:
            raise GateError("invalid_commit")
        tree = git(args.repo, "rev-parse", args.commit + "^{tree}")
        if args.template:
            print(json.dumps(template(args.commit, tree), indent=2))
            return 0
        _, manifest = read_document(args.manifest)
        report = evaluate(manifest, args.manifest.parent, args.commit, tree)
        print(json.dumps(report, indent=2))
        return 0 if report["remaining"] == 0 else 1
    except (GateError, AcceptanceError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"decision": "no_go", "public_release_authorized": False,
                          "error": str(exc) if isinstance(exc, GateError) else type(exc).__name__}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
