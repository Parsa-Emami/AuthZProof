import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/run_tests.py"


class TestRunnerTests(unittest.TestCase):
    def execute(self, source, strict=False):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "test_example.py").write_text(source, encoding="utf-8")
            args = [sys.executable, str(SCRIPT), "--start-directory", directory]
            if strict:
                args.append("--require-no-skips")
            result = subprocess.run(args, capture_output=True, text=True, timeout=15)
            return result.returncode, json.loads(result.stdout)

    def test_success(self):
        code, report = self.execute("import unittest\nclass Example(unittest.TestCase):\n def test_ok(self): pass\n", True)
        self.assertEqual(code, 0)
        self.assertEqual(report["tests_run"], 1)
        self.assertEqual(report["tests_passed"], 1)
        self.assertTrue(report["passed"])

    def test_skip_policy(self):
        source = ("import unittest\nclass Example(unittest.TestCase):\n"
                  " def test_ok(self): pass\n @unittest.skip('fixture')\n def test_skip(self): pass\n")
        self.assertEqual(self.execute(source)[0], 0)
        code, report = self.execute(source, True)
        self.assertEqual(code, 1)
        self.assertEqual(report["skipped"], 1)

    def test_suite_without_passing_tests(self):
        source = "import unittest\nclass Example(unittest.TestCase):\n @{}\n def test_fixture(self): self.fail()\n"
        for decorator in ("unittest.skip('fixture')", "unittest.expectedFailure"):
            with self.subTest(decorator=decorator):
                code, report = self.execute(source.format(decorator))
                self.assertEqual(code, 1)
                self.assertEqual(report["tests_run"], 1)
                self.assertEqual(report["tests_passed"], 0)

    def test_mixed_success_and_expected_failure_is_rejected(self):
        source = ("import unittest\nclass Example(unittest.TestCase):\n"
                  " def test_ok(self): pass\n @unittest.expectedFailure\n def test_expected(self): self.fail()\n")
        for strict in (False, True):
            with self.subTest(strict=strict):
                code, report = self.execute(source, strict)
                self.assertEqual(code, 1)
                self.assertEqual(report["tests_run"], 2)
                self.assertEqual(report["tests_passed"], 1)
                self.assertEqual(report["expected_failures"], 1)
                self.assertFalse(report["passed"])

    def test_failure(self):
        code, report = self.execute("import unittest\nclass Example(unittest.TestCase):\n def test_fail(self): self.fail()\n")
        self.assertEqual(code, 1)
        self.assertEqual(report["failures"], 1)

    def test_multiple_subtest_failures_count_once_for_suite_size(self):
        source = ("import unittest\nclass Example(unittest.TestCase):\n"
                  " def test_ok(self): pass\n def test_subtests(self):\n"
                  "  for index in range(2):\n   with self.subTest(index=index): self.fail()\n")
        code, report = self.execute(source)
        self.assertEqual(code, 1)
        self.assertEqual(report["tests_run"], 2)
        self.assertEqual(report["tests_passed"], 1)
        self.assertEqual(report["failures"], 2)

    def test_empty_suite(self):
        code, report = self.execute("")
        self.assertEqual(code, 1)
        self.assertEqual(report["tests_run"], 0)
