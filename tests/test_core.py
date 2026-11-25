import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from authzproof.core import InputError, operations_from_spec, policy_cases, read_json, sarif, validate_observations, verify


class OfflineContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = read_json(ROOT / "examples/openapi.json")
        cls.policy = read_json(ROOT / "examples/policy.json")
        cls.ops = operations_from_spec(cls.spec)
        cls.cases = policy_cases(cls.policy, cls.ops)

    def test_operation_registry(self):
        self.assertEqual(len(self.ops), 4)
        self.assertEqual(self.ops["getApplication"]["method"], "GET")

    def test_pass_fixture(self):
        obs = validate_observations(read_json(ROOT / "examples/observations-pass.json"), self.cases)
        report = verify(self.cases, obs)
        self.assertEqual(report["summary"], {"total": 6, "passed": 6, "failed": 0})
        self.assertEqual(sarif(report)["runs"][0]["results"], [])

    def test_fail_fixture_reports_two_failures(self):
        obs = validate_observations(read_json(ROOT / "examples/observations-fail.json"), self.cases)
        report = verify(self.cases, obs)
        self.assertEqual(report["summary"]["failed"], 2)
        self.assertEqual({r["ruleId"] for r in sarif(report)["runs"][0]["results"]}, {"AZP001", "AZP002"})

    def test_openapi_versions(self):
        spec = copy.deepcopy(self.spec)
        spec["openapi"] = "3.0.3"
        self.assertEqual(operations_from_spec(spec), self.ops)
        for version in ("2.0", "3.2.0", "3.1.invalid"):
            spec["openapi"] = version
            with self.subTest(version=version), self.assertRaises(InputError):
                operations_from_spec(spec)

    def test_duplicate_operation_id_rejected(self):
        spec = copy.deepcopy(self.spec)
        spec["paths"]["/another"] = {"get": {"operationId": "getApplication"}}
        with self.assertRaises(InputError):
            operations_from_spec(spec)

    def test_invalid_operation_id_rejected(self):
        spec = copy.deepcopy(self.spec)
        spec["paths"]["/another"] = {"get": {"operationId": "bad|id"}}
        with self.assertRaises(InputError):
            operations_from_spec(spec)

    def test_missing_operation_id_rejected(self):
        spec = {"openapi": "3.1.0", "paths": {"/something": {"get": {}}}}
        with self.assertRaises(InputError):
            operations_from_spec(spec)

    def test_duplicate_case_id_rejected(self):
        p = copy.deepcopy(self.policy)
        p["cases"].append(copy.deepcopy(p["cases"][0]))
        with self.assertRaises(InputError):
            policy_cases(p, self.ops)

    def test_unknown_operation_rejected(self):
        p = copy.deepcopy(self.policy)
        p["cases"][0]["operation_id"] = "fakeOperation"
        with self.assertRaises(InputError):
            policy_cases(p, self.ops)

    def test_invalid_allowed_status_rejected(self):
        p = copy.deepcopy(self.policy)
        p["cases"][0]["expected_status"] = 401
        with self.assertRaises(InputError):
            policy_cases(p, self.ops)

    def test_invalid_denied_status_rejected(self):
        p = copy.deepcopy(self.policy)
        p["cases"][1]["expected_status"] = 200
        with self.assertRaises(InputError):
            policy_cases(p, self.ops)

    def test_boolean_status_rejected(self):
        observations = {"version": "1", "observations": [{"case_id": "allow_owner_list", "status": True}]}
        with self.assertRaises(InputError):
            validate_observations(observations, self.cases)

    def test_unknown_observation_rejected(self):
        observations = {"version": "1", "observations": [{"case_id": "unknown", "status": 200}]}
        with self.assertRaises(InputError):
            validate_observations(observations, self.cases)

    def test_duplicate_observation_rejected(self):
        observations = {"version": "1", "observations": [{"case_id": "allow_owner_list", "status": 200}] * 2}
        with self.assertRaises(InputError):
            validate_observations(observations, self.cases)

    def test_never_accept_response_payload_or_token(self):
        observations = {"version": "1", "observations": [{"case_id": "allow_owner_list", "status": 200, "Authorization": "secret"}]}
        with self.assertRaises(InputError):
            validate_observations(observations, self.cases)

    def test_json_only_non_object_rejected(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d:
            path = Path(d) / "bad.json"
            path.write_text("[]")
            with self.assertRaises(InputError):
                read_json(path)

    def test_cli_plan_pass_and_fail_exit_codes(self):
        base = [sys.executable, "-m", "authzproof"]
        env = __import__("os").environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        common = ["--spec", str(ROOT / "examples/openapi.json"), "--policy", str(ROOT / "examples/policy.json")]
        doctor = subprocess.run(base + ["doctor"], env=env, capture_output=True, text=True, check=False)
        self.assertEqual(doctor.returncode, 0, doctor.stderr)
        plan = subprocess.run(base + ["plan"] + common, env=env, capture_output=True, text=True, check=False)
        self.assertEqual(plan.returncode, 0, plan.stderr)
        self.assertIn("deny_cross_tenant_bola", plan.stdout)
        passing = subprocess.run(base + ["verify"] + common + ["--observations", str(ROOT / "examples/observations-pass.json")], env=env, capture_output=True, text=True, check=False)
        self.assertEqual(passing.returncode, 0, passing.stderr)
        self.assertEqual(json.loads(passing.stdout)["summary"]["failed"], 0)
        failing = subprocess.run(base + ["verify"] + common + ["--observations", str(ROOT / "examples/observations-fail.json"), "--format", "sarif"], env=env, capture_output=True, text=True, check=False)
        self.assertEqual(failing.returncode, 1, failing.stderr)
        self.assertEqual(json.loads(failing.stdout)["version"], "2.1.0")


if __name__ == "__main__":
    unittest.main()
