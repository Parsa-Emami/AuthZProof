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
