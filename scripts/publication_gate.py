"""Read-only structural preflight for the first alpha; never publish or sign."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tarfile
import tomllib
import zipfile
from pathlib import Path

import alpha_gate
from acceptance import AcceptanceError, git
from distribution_check import DistributionError, expected_source, verify_sdist, verify_wheel
from integration_gate import IntegrationError, evaluate as integrated
from release_candidate import CandidateError, metadata_check
from wheel_sbom import WheelError

VERSION = "0.1.0a1"
TAG = "v0.1.0-alpha.1"
ROOT = Path(__file__).resolve().parents[1]
WHEEL = f"authzproof-{VERSION}-py3-none-any.whl"
SDIST = f"authzproof-{VERSION}.tar.gz"
FILES = {WHEEL, SDIST, "core-sbom.json"}


class PublicationError(ValueError):
    pass


def check_digest(raw, expected):
    if not isinstance(expected, str) or not alpha_gate.DIGEST.fullmatch(expected):
        raise PublicationError("invalid_trusted_digest")
    if hashlib.sha256(raw).hexdigest() != expected:
        raise PublicationError("trusted_digest_mismatch")


def bounded_bytes(path, limit=32 * 1024 * 1024):
    if not path.is_file() or path.is_symlink():
        raise PublicationError("artifact_not_regular")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if not 0 < len(data) <= limit:
        raise PublicationError("artifact_size_limit")
    return data


def bundle_check(directory, commit, tree, manifest_path, trusted_digest, sums_path):
    raw, doc = alpha_gate.read_document(manifest_path)
    check_digest(raw, trusted_digest)
    alpha_gate.exact(doc, ("version", "commit", "tree", "files"))
    if type(doc["version"]) is not int or doc["version"] != 1 or doc["commit"] != commit or doc["tree"] != tree:
        raise PublicationError("bundle_identity_mismatch")
    alpha_gate.exact(doc["files"], FILES)
    if directory.is_symlink() or not directory.is_dir() or {p.name for p in directory.iterdir()} != FILES:
        raise PublicationError("bundle_membership_mismatch")
    for name, digest in doc["files"].items():
        check_digest(bounded_bytes(directory / name), digest)
    expected = "".join(f"{digest}  {name}\n" for name, digest in sorted(doc["files"].items())).encode("ascii")
    if bounded_bytes(sums_path, 4096) != expected:
        raise PublicationError("checksum_file_mismatch")
    return doc


def evaluate(repo, commit, reviewed_head, prior_main, alpha_manifest, alpha_digest,
             directory, bundle_manifest, bundle_digest, sums):
    if git(repo, "rev-parse", "--verify", "refs/remotes/origin/main^{commit}") != commit:
        raise PublicationError("not_fetched_origin_main")
    history = integrated(repo, reviewed_head, prior_main, commit)
    if not history["passed"]:
        raise PublicationError("integrated_history_failed")
    tree, expected = expected_source(repo, commit)
    raw = subprocess.check_output(["git", "-C", str(repo), "show", commit + ":pyproject.toml"], timeout=30)
    project = tomllib.loads(raw.decode("utf-8"))["project"]
    if project["version"] != VERSION or project["name"] != "authzproof":
        raise PublicationError("alpha_version_mismatch")
    raw, evidence = alpha_gate.read_document(alpha_manifest)
    check_digest(raw, alpha_digest)
    report = alpha_gate.evaluate(evidence, alpha_manifest.parent, commit, tree)
    if report["remaining"]:
        return {"decision": "no_go", "remaining_evidence": report["remaining"],
                "commit": commit, "tree": tree, "public_release_authorized": False}
    doc = bundle_check(directory, commit, tree, bundle_manifest, bundle_digest, sums)
    checked = verify_wheel(directory / WHEEL, expected)
    sdist = verify_sdist(directory / SDIST, expected)
    metadata_check(directory / WHEEL, project)
    _, sbom = alpha_gate.read_document(directory / "core-sbom.json")
    if sbom != checked["core_sbom"] or checked["sha256"] != doc["files"][WHEEL] or sdist["sha256"] != doc["files"][SDIST]:
        raise PublicationError("artifact_or_sbom_mismatch")
    return {"version": 1, "commit": commit, "tree": tree, "package_version": VERSION, "target_tag": TAG,
            "evidence_manifest_sha256": alpha_digest, "bundle_manifest_sha256": bundle_digest,
            "remaining_evidence": 0, "decision": "ready_for_manual_publication_review",
            "public_release_authorized": False,
            "limitations": "Trusted local evidence and fetched ref only; no live ruleset, signatures, reviewer identity, official SBOM validation or publication performed."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT)
    for arg in ("commit", "reviewed-head", "prior-main", "alpha-digest", "bundle-digest"):
        parser.add_argument("--" + arg, required=True)
    for arg in ("alpha-manifest", "bundle", "bundle-manifest", "sums"):
        parser.add_argument("--" + arg, required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = evaluate(args.repo, args.commit, args.reviewed_head, args.prior_main,
                          args.alpha_manifest, args.alpha_digest, args.bundle, args.bundle_manifest,
                          args.bundle_digest, args.sums)
    except (PublicationError, alpha_gate.GateError, IntegrationError, AcceptanceError, DistributionError,
            CandidateError, WheelError, OSError, ValueError, KeyError, TypeError, tarfile.TarError,
            zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        print(json.dumps({"decision": "no_go", "public_release_authorized": False,
                          "error": str(exc) if isinstance(exc, PublicationError) else type(exc).__name__}))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["remaining_evidence"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
