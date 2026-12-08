import http.client
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from queue import Queue
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "examples/openapi.json"
MATRIX = ROOT / "examples/matrix.json"


class IntegratedCLITests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="authzproof integration ")
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8")
        self.command = [sys.executable, "-m", "authzproof"]

    def execute(self, *args, expected=0):
        result = subprocess.run([*self.command, *args], cwd=self.directory, env=self.env,
                                capture_output=True, encoding="utf-8", timeout=45, check=False)
        self.assertEqual(result.returncode, expected, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def save(self, name, content):
        path = self.directory / name
        path.write_text(content, encoding="utf-8")
        return path

    def test_matrix_policy_migration_and_verification(self):
        matrix = ["matrix", "--spec", SPEC, "--matrix", MATRIX]
        report = json.loads(self.execute(*matrix, "--require-complete", expected=1))
        policy = self.save("matrix policy.json", self.execute(*matrix, "--format", "policy", "--allow-partial"))
        common = ["--spec", SPEC, "--policy", policy]
        cases = json.loads(self.execute("plan", *common, "--format", "json"))["cases"]
        self.assertEqual(len(cases), report["summary"]["resolved"])
        observed = [{"case_id": case["id"], "status": case["expected_status"]} for case in cases]
        observations = self.save("recorded outcomes.json", json.dumps({"version": "1", "observations": observed}))
        migrated = self.save("canonical outcomes.json", self.execute("migrate", *common, "--observations", observations))
        verified = json.loads(self.execute("verify", *common, "--observations", migrated))
        self.assertEqual(verified["summary"]["passed"], len(cases))
        incomplete = self.save("incomplete.json", json.dumps({"version": "1", "observations": observed[1:]}))
        failed = json.loads(self.execute("verify", *common, "--observations", incomplete, expected=1))
        self.assertEqual(failed["summary"]["failed"], 1)
        scope = json.loads(self.execute("scope", "--spec", SPEC, "--matrix", MATRIX))
        self.assertFalse(scope["execution_authorized"])
        self.assertFalse(scope["network_requests"])

    def test_report_exports_match_dashboard_snapshot(self):
        baseline = self.save("baseline.json", self.execute("orchestration", "--lab", "fixed"))
        current = self.save("current.json", self.execute("orchestration", "--lab", "vulnerable", expected=1))
        selection = ["--evidence", current, "--baseline", baseline]
        exported = {
            fmt: self.execute("report", *selection, "--format", fmt, expected=1).removesuffix("\n")
            for fmt in ("json", "sarif", "junit", "html")
        }
        self.assertEqual(json.loads(exported["json"])["comparison"]["regression_candidates"], 8)
        self.assertEqual(json.loads(self.execute("orchestration", "--verify-evidence", current, expected=1)),
                         json.loads(current.read_text(encoding="utf-8")))

        with subprocess.Popen([*self.command, "dashboard", *selection], cwd=self.directory, env=self.env,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, encoding="utf-8") as server:
            try:
                startup = Queue()
                reader = threading.Thread(target=lambda: startup.put(server.stdout.readline()), daemon=True)
                reader.start()
                prefix = "Local read-only dashboard: "
                address = startup.get(timeout=45).strip()
                self.assertTrue(address.startswith(prefix))
                url = urlsplit(address.removeprefix(prefix))
                self.assertEqual(url.hostname, "127.0.0.1")
                for fmt, output in exported.items():
                    with self.subTest(format=fmt):
                        connection = http.client.HTTPConnection("127.0.0.1", url.port, timeout=5)
                        try:
                            connection.request("GET", url.path + "export/" + fmt)
                            with connection.getresponse() as response:
                                self.assertEqual(response.status, 200)
                                actual = response.read().decode("utf-8")
                                self.assertEqual(actual, output)
                        finally:
                            connection.close()
            finally:
                server.kill()
                server.wait(timeout=10)
                reader.join(timeout=5)

    def test_benchmark_run_verify_compare_and_render(self):
        result = self.execute("benchmark", "--run", "standard", "--iterations", "3", "--p95-ms", "10000")
        report = self.save("benchmark.json", result)
        verified = json.loads(self.execute("benchmark", "--verify", report))
        self.assertEqual(verified, json.loads(result))
        self.assertTrue(all(sample["cases"] == 36 for sample in verified["samples"]))
        compared = json.loads(self.execute("benchmark", "--compare", report, report))
        self.assertTrue(compared["comparable"])
        self.assertTrue(compared["passed"])
        self.assertIn(verified["report_sha256"], self.execute("benchmark", "--html", report))
