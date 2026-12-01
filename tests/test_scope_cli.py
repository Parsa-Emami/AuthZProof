import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from authzproof.contracts import schema_document

ROOT = Path(__file__).resolve().parents[1]


class ScopeCLITests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.manifest_file = self.path / "local-scope.json"
        self.stop_file = self.path / "STOP"
        self.args = ["scope", "--spec", str(ROOT / "examples/openapi.json"),
                     "--matrix", str(ROOT / "examples/matrix.json")]
        plan = self.run_cli(self.args)
        self.assertEqual(plan[0], 0)
        self.assertTrue(plan[1]["eligible"])
        self.assertTrue(plan[1]["excluded"])
        case = plan[1]["eligible"][0]
        now = datetime.now(timezone.utc).replace(microsecond=0)
        self.manifest = {"version": "1", "approval_id": "test-only", "approved": True,
                         "revoked": False, "purpose": "synthetic-local-lab",
                         "issued_at": (now - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "expires_at": (now + timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "plan_digest": plan[1]["plan_digest"], "target_origin": "http://127.0.0.1:8080",
                         "routes": [{k: case[k] for k in ("operation_id", "method", "path")}],
                         "case_ids": [case["case_id"]], "max_requests": 1, "max_concurrency": 1,
                         "mode": "dry-run", "dns": False, "redirects": False, "proxy": False}
        self.write()
        self.check_args = self.args + ["--manifest", str(self.manifest_file),
                                       "--stop-file", str(self.stop_file)]

    def write(self):
        self.manifest_file.write_text(json.dumps(self.manifest), encoding="utf-8")

    def run_cli(self, args):
        proc = subprocess.run([sys.executable, "-m", "authzproof", *args],
                              cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
                              capture_output=True, text=True, timeout=30)
        self.assertIn(proc.returncode, (0, 2), proc.stderr)
        return proc.returncode, json.loads(proc.stdout)

    def test_review_and_confirm(self):
        code, review = self.run_cli(self.check_args)
        self.assertEqual(code, 0)
        self.assertEqual(review["decision"], "review_only")
        code, result = self.run_cli(self.check_args + ["--confirm", review["manifest_digest"]])
        self.assertEqual(code, 0)
        self.assertEqual(result["decision"], "dry_run_pass")
        self.assertEqual(len(result["audit"]), 1)
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["network_requests"])

    def test_drift_stop_and_no_confirmation(self):
        _, review = self.run_cli(self.check_args)
        self.manifest["max_requests"] = 2
        self.write()
        code, result = self.run_cli(self.check_args + ["--confirm", review["manifest_digest"]])
        self.assertEqual((code, result["decision"]), (2, "denied"))
        self.stop_file.touch()
        code, result = self.run_cli(self.check_args)
        self.assertEqual((code, result["reason"]), (2, "emergency_stop_present"))
        code, result = self.run_cli(self.args + ["--confirm", "a" * 64])
        self.assertEqual((code, result["reason"]), (2, "manifest_required"))

    def test_scope_schema(self):
        code, schema = self.run_cli(["schema", "scope"])
        self.assertEqual(code, 0)
        self.assertEqual(schema, schema_document("scope"))
        if importlib.util.find_spec("jsonschema") is None:
            return
        from jsonschema import Draft202012Validator
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        validator.validate(self.manifest)
        self.manifest["redirects"] = True
        self.assertFalse(validator.is_valid(self.manifest))


if __name__ == "__main__":
    unittest.main()
