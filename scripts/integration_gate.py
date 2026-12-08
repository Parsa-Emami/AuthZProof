"""Read-only ancestry and tree-identity gate; never merges or publishes."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path

SHA = re.compile(r"[0-9a-f]{40}")
ANCHORS = {
    "main-baseline": "ba6233986374e135552bd810297e390a788962bf",
    "PR-4": "b3eadfeb2f03b99421d9da67aef556e22af412fe",
    "PR-5": "1da04e5eced45ce14184db7332c35cc71a818350",
    "PR-6": "0273fddd57c78d3c108b501d8c7bb41c50ec5adf",
    "PR-7": "722073e8d97c81fea0456fa0f0b0a26e5c79c6da",
    "PR-8": "02c2f25dd8c49e7e9faa19401e5e0302cf7fa2fc",
    "PR-9": "f2d26ae9eac42b0097d2c4c95c69fd348c9b521f",
    "PR-10": "898e7668acc7fd5d37fdafd3e8d7a7d32697c2a3",
    "FINAL-01C": "6e99be43fbef7b51ba6e9f8bed4ba19f89c08900"
}
ROOT = Path(__file__).resolve().parents[1]


class IntegrationError(ValueError):
    pass


def invoke(repo, *args):
    # Do not let replace refs silently substitute reviewed commit objects.
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1")
    return subprocess.run(["git", "-C", str(repo), *args], env=env,
                          capture_output=True, encoding="utf-8", timeout=30, check=False)


def git(repo, *args):
    result = invoke(repo, *args)
    if result.returncode:
        raise IntegrationError("git_command_failed:" + args[0])
    return result.stdout.strip()


def identity(repo, sha):
    if not isinstance(sha, str) or not SHA.fullmatch(sha):
        raise IntegrationError("full_commit_sha_required")
    if git(repo, "rev-parse", "--verify", sha + "^{commit}") != sha:
        raise IntegrationError("commit_identity_mismatch")
    return git(repo, "rev-parse", sha + "^{tree}")


def ancestor(repo, older, newer):
    result = invoke(repo, "merge-base", "--is-ancestor", older, newer)
    if result.returncode not in (0, 1):
        raise IntegrationError("ancestry_unavailable")
    return result.returncode == 0


def evaluate(repo, candidate, base, merged=None, *, anchors=None):
    if git(repo, "rev-parse", "--is-shallow-repository") != "false":
        raise IntegrationError("full_history_required")
    anchors = ANCHORS if anchors is None else anchors
    candidate_tree = identity(repo, candidate)
    base_tree = identity(repo, base)
    rows = []
    for label, sha in anchors.items():
        identity(repo, sha)
        rows.append({"name": label, "commit": sha, "preserved": ancestor(repo, sha, candidate)})
    base_preserved = ancestor(repo, base, candidate)
    blockers = [row["name"] for row in rows if not row["preserved"]]
    if not base_preserved:
        blockers.append("base_not_ancestor_of_candidate")
    result = {"version": 1, "candidate": candidate, "candidate_tree": candidate_tree,
              "base": base, "base_tree": base_tree, "base_preserved": base_preserved,
              "anchors": rows, "merged": merged, "merged_tree": None,
              "merge_preserves_history": None, "merge_tree_matches": None,
              "blockers": blockers, "passed": False, "release_authorized": False}
    if merged is not None:
        result["merged_tree"] = identity(repo, merged)
        result["merge_preserves_history"] = ancestor(repo, candidate, merged) and ancestor(repo, base, merged)
        result["merge_tree_matches"] = result["merged_tree"] == candidate_tree
        if not result["merge_preserves_history"]:
            blockers.append("merged_history_not_preserved")
        if not result["merge_tree_matches"]:
            blockers.append("merged_tree_differs_from_reviewed_candidate")
    result["passed"] = not blockers
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--merged")
    args = parser.parse_args(argv)
    try:
        report = evaluate(args.repo, args.candidate, args.base, args.merged)
    except (IntegrationError, OSError, UnicodeError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"passed": False, "release_authorized": False,
                          "error": str(exc) if isinstance(exc, IntegrationError) else type(exc).__name__}))
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
