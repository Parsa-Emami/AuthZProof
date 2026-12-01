from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

from acceptance import AcceptanceError, git
from wheel_sbom import WheelError, wheel_sbom

ROOT_FILES = frozenset({"LICENSE", "NOTICE.md", "README.md", "CHANGELOG.md", "SECURITY.md",
                        "CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "ROADMAP.md", "MANIFEST.in", "pyproject.toml"})
GENERATED = frozenset({"PKG-INFO", "setup.cfg", *("src/authzproof.egg-info/" + name for name in
                      ("PKG-INFO", "SOURCES.txt", "dependency_links.txt", "entry_points.txt", "requires.txt", "top_level.txt"))})
MAX_BYTES = 32 * 1024 * 1024
MAX_MEMBERS = 5000
SHA = re.compile(r"[0-9a-f]{40}")


class DistributionError(ValueError):
    pass


def blob_hash(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data, usedforsecurity=False).hexdigest()


def selected(path):
    return (path in ROOT_FILES or (path.startswith("src/authzproof/") and path.endswith((".py", ".json"))) or
            (path.startswith("docs/") and path.endswith(".md")) or
            (path.startswith("examples/") and path.endswith((".json", ".yaml"))) or
            (path.startswith(("scripts/", "tests/")) and path.endswith(".py")))


def safe_name(name):
    parts = PurePosixPath(name).parts
    if not parts or name.startswith("/") or ".." in parts or "\\" in name or ":" in name or any(ord(c) < 32 for c in name):
        raise DistributionError("unsafe_archive_member")
    if "/".join(parts) != name.rstrip("/"):
        raise DistributionError("noncanonical_archive_member")
    return parts


def expected_source(repo, commit):
    if not isinstance(commit, str) or not SHA.fullmatch(commit) or git(repo, "rev-parse", "--verify", commit + "^{commit}") != commit:
        raise DistributionError("invalid_commit")
    tree = git(repo, "rev-parse", commit + "^{tree}")
    expected = {}
    for entry in git(repo, "ls-tree", "-r", "-z", commit).split("\0"):
        if not entry:
            continue
        metadata, name = entry.split("\t", 1)
        if not selected(name):
            continue
        mode, kind, oid = metadata.split(" ")
        safe_name(name)
        if kind != "blob" or mode not in ("100644", "100755") or not SHA.fullmatch(oid):
            raise DistributionError("unsupported_source_entry")
        expected[name] = oid
    if not ROOT_FILES <= expected.keys() or not any(name.startswith("docs/") for name in expected):
        raise DistributionError("incomplete_source_tree")
    return tree, expected


def verify_sdist(path, expected):
    if path.stat().st_size > MAX_BYTES:
        raise DistributionError("sdist_size_limit")
    found, seen, root, total = set(), set(), None, 0
    with tarfile.open(path, "r:gz") as archive:
        for count, member in enumerate(archive, 1):
            parts = safe_name(member.name)
            if count > MAX_MEMBERS or member.name in seen or not (member.isdir() or member.isfile()):
                raise DistributionError("unsupported_sdist_entry")
            seen.add(member.name)
            if root is None:
                root = parts[0]
            if parts[0] != root or not re.fullmatch(r"authzproof-[0-9][A-Za-z0-9.]*", root):
                raise DistributionError("unexpected_sdist_root")
            total += member.size
            if total > MAX_BYTES:
                raise DistributionError("sdist_expanded_limit")
            if member.isdir():
                continue
            name = "/".join(parts[1:])
            if name not in expected and name not in GENERATED:
                raise DistributionError("unexpected_sdist_file")
            with archive.extractfile(member) as stream:
                data = stream.read(MAX_BYTES + 1)
            if name in expected and blob_hash(data) != expected[name]:
                raise DistributionError("sdist_source_mismatch")
            found.add(name)
    if not expected.keys() <= found or not {"PKG-INFO", "setup.cfg"} <= found:
        raise DistributionError("sdist_missing_source")
    return {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "matched_source_files": len(expected)}


def verify_wheel(path, expected):
    sbom = wheel_sbom(path)
    runtime = {name[4:]: oid for name, oid in expected.items() if name.startswith("src/authzproof/")}
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        meta = [name for name in names if name.endswith(".dist-info/METADATA")]
        prefix = meta[0].rsplit("/", 1)[0] + "/"
        allowed = {prefix + name for name in ("METADATA", "WHEEL", "RECORD", "entry_points.txt", "top_level.txt", "licenses/LICENSE", "licenses/NOTICE.md")}
        if names != runtime.keys() | allowed:
            raise DistributionError("unexpected_wheel_members")
        for name, oid in runtime.items():
            if blob_hash(archive.read(name)) != oid:
                raise DistributionError("wheel_source_mismatch")
        for name in ("LICENSE", "NOTICE.md"):
            if blob_hash(archive.read(prefix + "licenses/" + name)) != expected[name]:
                raise DistributionError("wheel_license_mismatch")
        if archive.read(prefix + "entry_points.txt").decode("utf-8").strip() != "[console_scripts]\nauthzproof = authzproof.cli:main":
            raise DistributionError("wheel_entry_point_mismatch")
    return {"sha256": sbom["metadata"]["component"]["hashes"][0]["content"], "matched_runtime_files": len(runtime), "core_sbom": sbom}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare distribution contents with a trusted exact Git commit")
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--commit", required=True)
    parser.add_argument("--sdist", type=Path, required=True)
    parser.add_argument("--wheel", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        tree, expected = expected_source(args.repo, args.commit)
        report = {"version": 1, "commit": args.commit, "tree": tree,
                  "sdist": verify_sdist(args.sdist, expected), "wheel": verify_wheel(args.wheel, expected),
                  "source_content_matches": True, "public_release_authorized": False}
    except (DistributionError, WheelError, AcceptanceError, OSError, ValueError, KeyError, tarfile.TarError, zipfile.BadZipFile, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"source_content_matches": False, "public_release_authorized": False,
                          "error": str(exc) if isinstance(exc, (DistributionError, WheelError)) else type(exc).__name__}))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
