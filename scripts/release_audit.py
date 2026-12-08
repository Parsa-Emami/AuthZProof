from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

MAX_COMMITS = 2000
MAX_OBJECTS = 20000
MAX_OBJECT_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
SHA = re.compile(rb"[0-9a-f]{40}")
RULES = {
    "private_key": re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----"),
    "github_token": re.compile(rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b"),
    "aws_access_id": re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "jwt_like": re.compile(rb"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    "credential_uri": re.compile(rb"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|https?)://[^/\s:@]+:[^/\s@]+@", re.I),
    "secret_assignment": re.compile(rb"\b(?:password|api[_-]?key|client[_-]?secret|access[_-]?token)\s*[:=]\s*[\"'][^\"'\r\n]{12,}[\"']", re.I),
}
PATH_RULE = re.compile(rb"(?:^|/)(?:\.env(?:\.|$)|id_rsa(?:$|/)|id_ed25519(?:$|/))|\.(?:pem|key|p12|pfx)$", re.I)


class AuditError(RuntimeError):
    pass


def git(repo: Path, *args: str) -> bytes:
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                            env=dict(os.environ, GIT_NO_REPLACE_OBJECTS="1"), timeout=30, check=False)
    if result.returncode:
        raise AuditError("git_command_failed")
    return result.stdout


def sensitive_path(path: bytes, *, historical=False) -> bool:
    parts = path.lower().split(b"/")
    name = parts[-1]
    # Examples may be tracked, but historical env examples still require review.
    env_file = name == b".env" or name.startswith(b".env.")
    if env_file and (historical or not name.endswith(b".example")):
        return True
    if any(part in (b"private-audit", b".wheel-test") for part in parts):
        return True
    if name in (b"auth.json", b"credentials.json", b"secrets.json", b"id_rsa", b"id_ed25519"):
        return True
    if (name.endswith((b".pem", b".key", b".p12", b".pfx", b"with-env.zip", b".tfstate"))
            or b".tfstate." in name):
        return True
    normalized = b"/" + b"/".join(parts)
    return any(fragment in normalized for fragment in (
        b"/storage/logs/", b"/storage/framework/sessions/", b"/storage/framework/cache/",
        b"/storage/framework/views/", b"/bootstrap/cache/")) or (
        historical and bool(PATH_RULE.search(path)))


def tracked_audit(repo: Path) -> dict:
    paths = git(repo, "ls-files", "-z").split(b"\0")
    paths = [path for path in paths if path]
    count = sum(sensitive_path(path) for path in paths)
    return {"version": 1, "tracked_paths": len(paths), "sensitive_path_count": count,
            "pattern_scan_clear": count == 0, "public_release_authorized": False}


def email_counts(kind, content):
    if kind not in (b"commit", b"tag"):
        return 0, 0
    headers = content.split(b"\n\n", 1)[0]
    emails = re.findall(rb"^(?:author|committer|tagger) [^\r\n]* <([^<>\r\n]*)> [0-9]+ [+-][0-9]{4}$",
                        headers, re.M)
    return len(emails), sum(not email.lower().endswith((b"@users.noreply.github.com", b"@noreply.github.com"))
                            for email in emails)


def summary(report):
    # Never emit object IDs, path digests, email addresses or matched content in public CI.
    return {key: value for key, value in report.items() if key not in ("findings", "path_findings")} | {
        "content_finding_count": len(report["findings"]),
        "path_finding_count": len(report["path_findings"]),
    }


def audit(repo: Path) -> dict:
    if git(repo, "rev-parse", "--is-shallow-repository").strip() != b"false":
        raise AuditError("shallow_repository")
    refs = git(repo, "for-each-ref", "--format=%(objectname) %(refname)")
    head = git(repo, "rev-parse", "HEAD").strip()
    if not SHA.fullmatch(head) or not refs:
        raise AuditError("unsupported_or_empty_repository")
    # This scanner supports commit-rooted refs only; fail closed on other roots.
    for line in refs.splitlines():
        oid, name = line.split(b" ", 1)
        if name.startswith(b"refs/replace/"):
            raise AuditError("replace_ref_present")
        if not SHA.fullmatch(oid):
            raise AuditError("unsupported_ref_identity")
        git(repo, "rev-parse", "--verify", oid.decode("ascii") + "^{commit}")
    commits = git(repo, "rev-list", "--all", "HEAD").splitlines()
    if not 1 <= len(commits) <= MAX_COMMITS:
        raise AuditError("commit_budget_exceeded")
    entries = git(repo, "rev-list", "--objects", "--all", "HEAD").splitlines()
    objects = sorted({line.split(b" ", 1)[0] for line in entries})
    if not 1 <= len(objects) <= MAX_OBJECTS or any(not SHA.fullmatch(x) for x in objects):
        raise AuditError("object_budget_or_format")
    hits, path_hits = [], set()
    scanned, total, emails, non_noreply = 0, 0, 0, 0
    for raw in objects:
        oid = raw.decode("ascii")
        kind = git(repo, "cat-file", "-t", oid).strip()
        if kind == b"tree":
            continue
        if kind not in (b"blob", b"commit", b"tag"):
            raise AuditError("unsupported_object_type")
        size = int(git(repo, "cat-file", "-s", oid))
        if size > MAX_OBJECT_BYTES or total + size > MAX_TOTAL_BYTES:
            raise AuditError("content_budget_exceeded")
        content = git(repo, "cat-file", kind.decode("ascii"), oid)
        if len(content) != size:
            raise AuditError("object_size_mismatch")
        scanned += 1
        total += size
        count, non_private = email_counts(kind, content)
        emails += count
        non_noreply += non_private
        for rule, pattern in RULES.items():
            count = sum(1 for _ in pattern.finditer(content))
            if count:
                hits.append({"object": oid, "rule": rule, "count": count})
    for commit in commits:
        for entry in git(repo, "ls-tree", "-r", "-z", commit.decode("ascii")).split(b"\0"):
            if not entry:
                continue
            metadata, path = entry.split(b"\t", 1)
            mode, kind, oid = metadata.split(b" ")
            if kind != b"blob" or mode not in (b"100644", b"100755"):
                path_hits.add((oid.decode("ascii"), "unsupported_tree_entry", hashlib.sha256(path).hexdigest()))
            if sensitive_path(path, historical=True):
                path_hits.add((oid.decode("ascii"), "sensitive_filename", hashlib.sha256(path).hexdigest()))
    if refs != git(repo, "for-each-ref", "--format=%(objectname) %(refname)") or head != git(repo, "rev-parse", "HEAD").strip():
        raise AuditError("refs_changed_during_scan")
    return {"version": 1, "head": head.decode("ascii"), "ref_digest": hashlib.sha256(refs).hexdigest(),
            "commits": len(commits), "objects": len(objects), "scanned_content_objects": scanned,
            "scanned_bytes": total, "metadata_email_fields": emails,
            "metadata_non_noreply_fields": non_noreply, "findings": hits,
            "path_findings": [{"object": oid, "rule": rule, "path_digest": path} for oid, rule, path in sorted(path_hits)],
            "pattern_scan_clear": not (hits or path_hits), "public_release_authorized": False,
            "scope": "local reachable refs and HEAD; not reflogs, remote-only refs, assets or a legal/privacy audit"}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Redacted preliminary Git history pattern audit")
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--tracked-only", action="store_true")
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = tracked_audit(args.repo) if args.tracked_only else audit(args.repo)
    except (AuditError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        reason = str(exc) if isinstance(exc, AuditError) else type(exc).__name__
        print(json.dumps({"error": reason, "public_release_authorized": False}))
        return 2
    print(json.dumps(summary(result) if args.summary_only and not args.tracked_only else result, indent=2))
    return 0 if result["pattern_scan_clear"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
