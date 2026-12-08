import importlib.util
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("release_audit", Path(__file__).resolve().parents[1] / "scripts/release_audit.py")
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


@unittest.skipUnless(shutil.which("git"), "Git required")
class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Synthetic Test")
        self.git("config", "user.email", "synthetic@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        (self.repo / "readme.txt").write_text("synthetic\n")
        self.commit()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True).strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "synthetic")

    def test_clean_not_authorization(self):
        report = audit.audit(self.repo)
        self.assertTrue(report["pattern_scan_clear"])
        self.assertFalse(report["public_release_authorized"])
        self.assertEqual(report["commits"], 1)

    def test_deleted_secret_found_without_value(self):
        value = "ghp_" + "X" * 36
        path = self.repo / "old.txt"
        path.write_text(value)
        self.commit()
        path.unlink()
        self.commit()
        report = audit.audit(self.repo)
        self.assertFalse(report["pattern_scan_clear"])
        self.assertIn("github_token", [r["rule"] for r in report["findings"]])
        self.assertNotIn(value, json.dumps(report))

    def test_other_branch_and_tag(self):
        branch = self.git("branch", "--show-current")
        self.git("checkout", "-qb", "other")
        (self.repo / ".env").write_text("synthetic\n")
        self.commit()
        self.git("tag", "old")
        self.git("checkout", "-q", branch)
        self.git("branch", "-D", "other")
        report = audit.audit(self.repo)
        self.assertIn("sensitive_filename", [r["rule"] for r in report["path_findings"]])
        self.assertNotIn(".env", json.dumps(report))

    def test_shallow_rejected(self):
        target = Path(self.tmp.name) / "shallow"
        subprocess.check_call(["git", "clone", "-q", "--depth", "1", self.repo.as_uri(), str(target)])
        with self.assertRaisesRegex(audit.AuditError, "shallow_repository"):
            audit.audit(target)

    def test_budget_rejected(self):
        original = audit.MAX_OBJECT_BYTES
        audit.MAX_OBJECT_BYTES = 1
        self.addCleanup(setattr, audit, "MAX_OBJECT_BYTES", original)
        with self.assertRaisesRegex(audit.AuditError, "content_budget_exceeded"):
            audit.audit(self.repo)

    def test_private_audit_and_nested_sensitive_paths(self):
        for path in (b"vendor/private-audit/report.json", b"node_modules/.ENV",
                     b"nested/CREDENTIALS.JSON", b"x/state.tfstate.backup", b"KEY.PEM"):
            with self.subTest(path=path):
                self.assertTrue(audit.sensitive_path(path))
        self.assertFalse(audit.sensitive_path(b".env.example"))
        self.assertTrue(audit.sensitive_path(b".env.example", historical=True))
        self.assertFalse(audit.sensitive_path(b"examples/policy.json"))

    def test_tracked_guard_redacts_paths(self):
        path = self.repo / "private-audit"
        path.mkdir()
        (path / "report.json").write_text("synthetic")
        self.git("add", "-A")
        report = audit.tracked_audit(self.repo)
        self.assertEqual(report["sensitive_path_count"], 1)
        self.assertFalse(report["pattern_scan_clear"])
        self.assertNotIn("private-audit", json.dumps(report))

    def test_summary_omits_object_and_path_identifiers(self):
        (self.repo / ".env").write_text("synthetic")
        self.commit()
        report = audit.summary(audit.audit(self.repo))
        self.assertGreater(report["path_finding_count"], 0)
        self.assertNotIn("path_findings", report)
        self.assertNotIn("findings", report)
        self.assertGreater(report["metadata_non_noreply_fields"], 0)
        self.assertNotIn("synthetic@example.invalid", json.dumps(report))

    def test_metadata_email_classification(self):
        content = (b"author Example <example@users.noreply.github.com> 1 +0000\n"
                   b"committer Example <synthetic@example.invalid> 1 +0000\n\n"
                   b"author Fake <ignored@example.invalid> 1 +0000\n")
        self.assertEqual(audit.email_counts(b"commit", content), (2, 1))
        self.assertEqual(audit.email_counts(b"blob", content), (0, 0))

    def test_non_commit_ref_fails_closed(self):
        self.git("tag", "tree-root", "HEAD^{tree}")
        with self.assertRaises(audit.AuditError):
            audit.audit(self.repo)

    def test_replace_ref_fails_closed(self):
        previous = self.git("rev-parse", "HEAD")
        (self.repo / "readme.txt").write_text("other")
        self.commit()
        self.git("replace", previous, "HEAD")
        with self.assertRaisesRegex(audit.AuditError, "replace_ref_present"):
            audit.audit(self.repo)
