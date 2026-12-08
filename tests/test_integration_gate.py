import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import integration_gate as gate


@unittest.skipUnless(shutil.which("git"), "Git required for integration gate")
class IntegrationGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Synthetic Test")
        self.git("config", "user.email", "synthetic@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.base = self.commit("base")
        self.git("branch", "base-branch", self.base)
        self.anchor = self.commit("anchor")
        self.candidate = self.commit("candidate")
        self.anchors = {"stack": self.anchor}

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], encoding="utf-8").strip()

    def commit(self, content):
        (self.repo / "fixture.txt").write_text(content, encoding="utf-8")
        self.git("add", "fixture.txt")
        self.git("commit", "-qm", content)
        return self.git("rev-parse", "HEAD")

    def evaluate(self, candidate=None, base=None, merged=None):
        return gate.evaluate(self.repo, candidate or self.candidate, base or self.base,
                             merged, anchors=self.anchors)

    def test_candidate_passes_without_authorizing_release(self):
        report = self.evaluate()
        self.assertTrue(report["passed"])
        self.assertFalse(report["release_authorized"])
        self.assertIsNone(report["merge_tree_matches"])

    def test_missing_stack_commit(self):
        report = self.evaluate(candidate=self.base)
        self.assertFalse(report["passed"])
        self.assertIn("stack", report["blockers"])

    def test_advanced_base_blocks(self):
        self.git("checkout", "-q", "base-branch")
        drift = self.commit("different base")
        self.assertIn("base_not_ancestor_of_candidate", self.evaluate(base=drift)["blockers"])

    def test_preserving_merge_passes(self):
        self.git("checkout", "-q", "base-branch")
        self.git("merge", "--no-ff", "-qm", "reviewed merge", self.candidate)
        merged = self.git("rev-parse", "HEAD")
        report = self.evaluate(merged=merged)
        self.assertTrue(report["passed"])
        self.assertTrue(report["merge_tree_matches"])
        self.assertTrue(report["merge_preserves_history"])

    def test_changed_merge_tree_blocks(self):
        changed = self.commit("changed after review")
        self.assertIn("merged_tree_differs_from_reviewed_candidate", self.evaluate(merged=changed)["blockers"])

    def test_squash_same_tree_blocks(self):
        self.git("checkout", "-q", "base-branch")
        self.git("merge", "--squash", self.candidate)
        self.git("commit", "-qm", "squashed")
        report = self.evaluate(merged=self.git("rev-parse", "HEAD"))
        self.assertTrue(report["merge_tree_matches"])
        self.assertIn("merged_history_not_preserved", report["blockers"])

    def test_reject_symbolic_sha(self):
        with self.assertRaisesRegex(gate.IntegrationError, "full_commit_sha_required"):
            self.evaluate(candidate="HEAD")

    def test_reject_unknown_sha(self):
        with self.assertRaises(gate.IntegrationError):
            self.evaluate(candidate="0" * 40)

    def test_reject_shallow_history(self):
        clone = self.repo / "shallow"
        subprocess.run(["git", "clone", "-q", "--depth", "1", self.repo.as_uri(), str(clone)], check=True)
        with self.assertRaisesRegex(gate.IntegrationError, "full_history_required"):
            gate.evaluate(clone, self.candidate, self.base, anchors=self.anchors)
