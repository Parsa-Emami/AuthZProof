from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

MAX_ARCHIVE_BYTES = 32 * 1024 * 1024
MAX_FILES = 5000
SHA = re.compile(r"[0-9a-f]{40}")


class AcceptanceError(RuntimeError):
    pass


def git(repo, *args):
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                            encoding="utf-8", timeout=30, check=False)
    if result.returncode:
        raise AcceptanceError("git command failed: " + args[0])
    return result.stdout.strip()


def extract_snapshot(archive, target):
    if archive.stat().st_size > MAX_ARCHIVE_BYTES:
        raise AcceptanceError("archive size exceeds limit")
    total = 0
    names = set()
    with tarfile.open(archive, "r:") as stream:
        for count, member in enumerate(stream, 1):
            path = PurePosixPath(member.name)
            if (count > MAX_FILES or not path.parts or path.is_absolute() or
                    ".." in path.parts or "\\" in member.name or ":" in member.name or
                    not (member.isfile() or member.isdir()) or member.name in names):
                raise AcceptanceError("unsupported archive member")
            names.add(member.name)
            total += member.size
            if total > MAX_ARCHIVE_BYTES:
                raise AcceptanceError("expanded archive exceeds limit")
            destination = target.joinpath(*path.parts)
            if member.isdir():
                destination.mkdir(parents=True, exist_ok=True)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                with stream.extractfile(member) as source, destination.open("xb") as output:
                    shutil.copyfileobj(source, output)


def verify_snapshot(repo, commit, checkout):
    listing = git(repo, "ls-tree", "-r", "-z", commit)
    expected = {}
    for entry in listing.split("\0"):
        if not entry:
            continue
        metadata, path = entry.split("\t", 1)
        mode, kind, sha = metadata.split(" ")
        if mode not in ("100644", "100755") or kind != "blob":
            raise AcceptanceError("unsupported Git tree entry")
        expected[path] = sha
    actual = {}
    for path in checkout.rglob("*"):
        if path.is_file():
            content = path.read_bytes()
            header = f"blob {len(content)}\0".encode("ascii")
            actual[path.relative_to(checkout).as_posix()] = hashlib.sha1(header + content, usedforsecurity=False).hexdigest()
    if actual != expected:
        raise AcceptanceError("archive content differs from committed tree: "
                              f"missing={len(expected.keys() - actual.keys())}, "
                              f"extra={len(actual.keys() - expected.keys())}, "
                              f"changed={sum(expected[k] != actual[k] for k in expected.keys() & actual.keys())}")


def acceptance_environment(inherited):
    blocked = {"PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONINSPECT",
               "PYTHONNOUSERSITE", "PYTHONUTF8", "PYTHONIOENCODING"}
    env = {key: value for key, value in inherited.items() if key.upper() not in blocked}
    env.update(PYTHONNOUSERSITE="1", PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    return env


def acceptance(repo: Path, commit: str, *, require_extras=False, timeout=300):
    if not SHA.fullmatch(commit):
        raise AcceptanceError("full lowercase commit SHA required")
    if git(repo, "rev-parse", "--verify", commit + "^{commit}") != commit:
        raise AcceptanceError("commit mismatch")
    tree = git(repo, "rev-parse", commit + "^{tree}")
    evidence = {"version": 1, "commit": commit, "tree": tree,
                "utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
                "platform": platform.system(), "require_extras": require_extras,
                "snapshot": "git_archive", "steps": [], "passed": False}
    env = acceptance_environment(os.environ)
    with tempfile.TemporaryDirectory(prefix="authzproof-acceptance-") as tmp:
        root = Path(tmp)
        archive = root / "snapshot.tar"
        with archive.open("wb") as output:
            result = subprocess.run(["git", "-C", str(repo), "-c", "core.autocrlf=false", "-c", "core.eol=lf", "archive", "--format=tar", commit],
                                    stdout=output, stderr=subprocess.PIPE, timeout=30, check=False)
        if result.returncode:
            raise AcceptanceError("git archive failed")
        checkout = root / "snapshot"
        checkout.mkdir()
        extract_snapshot(archive, checkout)
        verify_snapshot(repo, commit, checkout)
        if not (checkout / "scripts/check.py").is_file():
            raise AcceptanceError("snapshot missing scripts/check.py")
        commands = []
        if require_extras:
            commands.append(("optional_dependencies", ["-c", "import yaml, jsonschema, packaging"]))
        commands.append(("full_check", ["scripts/check.py", *(["--require-extras"] if require_extras else [])]))
        for name, args in commands:
            try:
                result = subprocess.run([sys.executable, *args], cwd=checkout, env=env,
                                        timeout=timeout, check=False, stdout=sys.stderr,
                                        stderr=sys.stderr)
                evidence["steps"].append({"name": name, "exit_code": result.returncode})
                if result.returncode:
                    return evidence
            except subprocess.TimeoutExpired:
                evidence["steps"].append({"name": name, "exit_code": None, "reason": "timeout"})
                return evidence
    evidence["passed"] = True
    return evidence


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run AuthZProof checks on an exact local Git snapshot")
    parser.add_argument("--commit", required=True)
    parser.add_argument("--require-extras", action="store_true")
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args(argv)
    if not 1 <= args.timeout <= 1800:
        parser.error("timeout must be between 1 and 1800 seconds")
    try:
        result = acceptance(Path(__file__).resolve().parents[1], args.commit,
                            require_extras=args.require_extras, timeout=args.timeout)
    except (AcceptanceError, OSError, subprocess.TimeoutExpired, tarfile.TarError) as exc:
        print(json.dumps({"passed": False, "error": type(exc).__name__, "reason": str(exc)}))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
