import importlib.util
import io
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/acceptance.py"
SPEC = importlib.util.spec_from_file_location("acceptance", SCRIPT)
acceptance = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(acceptance)


@unittest.skipUnless(shutil.which("git"), "Git required for snapshot tests")
class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Synthetic Test")
        self.git("config", "user.email", "synthetic@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        (self.repo / "scripts").mkdir()
        self.check = self.repo / "scripts/check.py"

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True).strip()

    def commit(self, source):
        self.check.write_text(source, encoding="utf-8")
        self.git("add", "scripts/check.py")
        self.git("commit", "-qm", "synthetic snapshot")
        return self.git("rev-parse", "HEAD")

    def test_exact_snapshot_ignores_dirty_tree(self):
        sha = self.commit("raise SystemExit(0)\n")
        self.check.write_text("raise SystemExit(99)\n", encoding="utf-8")
        report = acceptance.acceptance(self.repo, sha)
        self.assertTrue(report["passed"])
        self.assertEqual(report["commit"], sha)
        self.assertEqual(report["tree"], self.git("rev-parse", sha + "^{tree}"))
        self.assertEqual(report["steps"], [{"name": "full_check", "exit_code": 0}])

    def test_archive_ignores_autocrlf_config(self):
        self.git('config', 'core.autocrlf', 'true')
        sha = self.commit('raise SystemExit(0)\n')
        self.assertTrue(acceptance.acceptance(self.repo, sha)['passed'])

    def test_non_ascii_tracked_path(self):
        self.commit("raise SystemExit(0)\n")
        (self.repo / "café.txt").write_bytes(b"synthetic")
        self.git("add", "café.txt")
        self.git("commit", "-qm", "unicode path fixture")
        self.assertTrue(acceptance.acceptance(self.repo, self.git("rev-parse", "HEAD"))["passed"])

    def test_failed_check_not_accepted(self):
        report = acceptance.acceptance(self.repo, self.commit("raise SystemExit(7)\n"))
        self.assertFalse(report["passed"])
        self.assertEqual(report["steps"][0]["exit_code"], 7)

    def test_timeout_not_accepted(self):
        report = acceptance.acceptance(self.repo, self.commit("import time\ntime.sleep(10)\n"), timeout=1)
        self.assertFalse(report["passed"])
        self.assertEqual(report["steps"][0]["reason"], "timeout")

    def test_reject_export_ignored_file(self):
        self.commit("raise SystemExit(0)\n")
        (self.repo / ".gitattributes").write_text("hidden.txt export-ignore\n", encoding="utf-8")
        (self.repo / "hidden.txt").write_text("synthetic\n", encoding="utf-8")
        self.git("add", ".gitattributes", "hidden.txt")
        self.git("commit", "-qm", "ignore fixture")
        with self.assertRaisesRegex(acceptance.AcceptanceError, "differs from committed tree"):
            acceptance.acceptance(self.repo, self.git("rev-parse", "HEAD"))

    def test_reject_non_sha(self):
        with self.assertRaises(acceptance.AcceptanceError):
            acceptance.acceptance(self.repo, "HEAD")

    def test_reject_missing_commit(self):
        with self.assertRaises(acceptance.AcceptanceError):
            acceptance.acceptance(self.repo, "0" * 40)


class EnvironmentTests(unittest.TestCase):
    def test_case_insensitive_python_environment_and_utf8(self):
        inherited = {"PythonPath": "unsafe", "PYTHONHOME": "unsafe", "pythonstartup": "unsafe",
                     "PythonInspect": "1", "pythonutf8": "0", "PythonIOEncoding": "ascii",
                     "PythonNoUserSite": "0", "Path": "keep"}
        self.assertEqual(acceptance.acceptance_environment(inherited),
                         {"Path": "keep", "PYTHONNOUSERSITE": "1", "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
        self.assertEqual(inherited["PythonPath"], "unsafe")


class ArchiveTests(unittest.TestCase):
    def test_reject_traversal_and_symlink(self):
        for name, kind in (("../escape", tarfile.REGTYPE), ("link", tarfile.SYMTYPE),
                           ("C:/escape", tarfile.REGTYPE), ("a\\b", tarfile.REGTYPE)):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                archive = root / "test.tar"
                with tarfile.open(archive, "w") as out:
                    item = tarfile.TarInfo(name)
                    item.type = kind
                    item.size = 0
                    item.linkname = "outside" if kind == tarfile.SYMTYPE else ""
                    out.addfile(item, io.BytesIO())
                target = root / "target"
                target.mkdir()
                with self.assertRaises(acceptance.AcceptanceError):
                    acceptance.extract_snapshot(archive, target)


if __name__ == "__main__":
    unittest.main()
