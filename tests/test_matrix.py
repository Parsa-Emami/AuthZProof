import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from authzproof.contracts import schema_document
from authzproof.core import policy_cases, verify
from authzproof.input import InputError, read_json
from authzproof.matrix import MatrixError, generate_matrix, export_policy
from authzproof.openapi import operations_from_spec

ROOT = Path(__file__).resolve().parents[1]


class MatrixTests(unittest.TestCase):
    def setUp(self):
        self.doc = read_json(ROOT / "examples/matrix.json")
        self.ops = operations_from_spec(read_json(ROOT / "examples/openapi.json"))

    def generate(self):
        return generate_matrix(self.doc, self.ops)

    def test_golden_counts_and_controls(self):
        report = self.generate()
        self.assertEqual(report["summary"], {
            "total": 24, "resolved": 20, "allow": 6, "deny": 14,
            "unknown": 4, "conflict": 0, "expectation_coverage_pct": 83.33,
            "positive_control": True, "negative_control": True})
        self.assertTrue(report["complete_controls"])
        self.assertFalse(report["complete_expectations"])
        self.assertFalse(report["network_requests"])
        self.assertEqual(report["excluded_operation_ids"], [])

    def test_roles_attributes_relations_and_scopes(self):
        rows = {(r["operation_id"], r["actor_id"], r["resource_id"]): r for r in self.generate()["rows"]}
        self.assertEqual(rows["getApplication", "alice", "app-a"]["state"], "allow")
        self.assertEqual(rows["getApplication", "alice", "app-b"]["state"], "deny")
        self.assertEqual(rows["getApplication", "reviewer", "app-a"]["state"], "unknown")
        self.assertEqual(rows["reviewApplication", "reviewer", "app-a"]["models"], ["ReBAC"])
        self.assertEqual(rows["reviewApplication", "reviewer", "app-b"]["state"], "unknown")
        self.assertEqual(rows["listAudit", "bob", "app-a"]["models"], ["RBAC"])
        self.doc["actors"][0]["scopes"] = []
        after = self.generate()
        self.assertEqual(after["summary"]["allow"], 4)

    def test_owner_and_unowned(self):
        rule = self.doc["rules"][0]
        rule["ownership"] = "owner"
        self.doc["resources"][0]["owner"] = None
        self.assertEqual(self.generate()["summary"]["allow"], 4)
        rule["ownership"] = "unowned"
        self.assertEqual(self.generate()["summary"]["allow"], 4)

    def test_deterministic_and_stable_ids(self):
        baseline = self.generate()
        for name in ("actors", "resources", "operation_resources", "relations", "rules"):
            self.doc[name].reverse()
        for row in self.doc["operation_resources"]:
            row["resource_ids"].reverse()
        self.assertEqual(baseline, self.generate())
        next(rule for rule in self.doc["rules"] if rule["id"] == "read-same")["expected_status"] = 201
        changed = self.generate()
        self.assertNotEqual(baseline["expectation_digest"], changed["expectation_digest"])
        self.assertEqual([r["case_id"] for r in baseline["rows"]], [r["case_id"] for r in changed["rows"]])

    def test_conflicting_rules_block_export(self):
        rule = copy.deepcopy(self.doc["rules"][0])
        rule.update(id="contradict", allowed=False, expected_status=403)
        self.doc["rules"].append(rule)
        report = self.generate()
        self.assertEqual(report["summary"]["conflict"], 4)
        with self.assertRaises(MatrixError):
            export_policy(report, True)

    def test_agreeing_rules_are_not_conflicts(self):
        rule = copy.deepcopy(self.doc["rules"][0])
        rule["id"] = "agree"
        self.doc["rules"].append(rule)
        report = self.generate()
        self.assertEqual(report["summary"]["conflict"], 0)
        self.assertTrue(any(r["matched_rules"] == ["agree", "read-same"] for r in report["rows"]))

    def test_partial_export_and_roundtrip(self):
        report = self.generate()
        with self.assertRaises(MatrixError):
            export_policy(report)
        policy = export_policy(report, True)
        cases = policy_cases(policy, self.ops)
        self.assertEqual(len(cases), 20)
        observations = {c["id"]: c["expected_status"] for c in cases}
        self.assertEqual(verify(cases, observations)["summary"]["failed"], 0)
        observations.pop(next(iter(observations)))
        self.assertEqual(verify(cases, observations)["summary"]["failed"], 1)

    def test_no_rules_never_infers_permissions(self):
        self.doc["rules"] = []
        report = self.generate()
        self.assertEqual(report["summary"]["unknown"], 24)
        self.assertFalse(report["complete_controls"])
        with self.assertRaises(MatrixError):
            export_policy(report, True)

    def test_excluded_operation_and_unused_rule(self):
        self.doc["operation_resources"].pop()
        self.doc["rules"] = [r for r in self.doc["rules"] if "listAudit" not in r["operations"]]
        self.doc["rules"][0]["actor_attributes"] = {"department": "missing"}
        report = self.generate()
        self.assertEqual(report["excluded_operation_ids"], ["listAudit"])
        self.assertIn("read-same", report["unused_rule_ids"])

    def test_invalid_references_and_shapes(self):
        for key, value in (("version", "2"), ("actors", []), ("rules", {}), ("relations", [dict(actor_id="missing", relation="x", resource_id="app-a")])):
            d = copy.deepcopy(self.doc)
            d[key] = value
            with self.subTest(key=key), self.assertRaises(InputError):
                generate_matrix(d, self.ops)
        self.doc["rules"][0]["expected_status"] = True
        with self.assertRaises(InputError):
            self.generate()

    def test_rule_constraints(self):
        for field, value in (("model", []), ("operations", ["missing"]), ("roles", ["unknown"]), ("expected_status", 403), ("actor_attributes", {"bad": []})):
            d = copy.deepcopy(self.doc)
            d["rules"][0][field] = value
            with self.subTest(field=field), self.assertRaises(InputError):
                generate_matrix(d, self.ops)

    def test_budget(self):
        self.doc["actors"] = [dict(id=f"a{i}", tenant="a", role="r", scopes=[], attributes={}) for i in range(101)]
        self.doc["resources"] = [dict(id=f"r{i}", tenant="a", owner=None, attributes={}) for i in range(100)]
        self.doc["operation_resources"] = [{"operation_id": "getApplication", "resource_ids": [r["id"] for r in self.doc["resources"]]}]
        self.doc["rules"], self.doc["relations"] = [], []
        with self.assertRaises(MatrixError):
            self.generate()

    def test_schema(self):
        schema = schema_document("matrix")
        self.assertEqual(schema["title"], "AuthZProof Matrix v1")
        if importlib.util.find_spec("jsonschema"):
            from jsonschema import Draft202012Validator
            Draft202012Validator.check_schema(schema)
            validator = Draft202012Validator(schema)
            validator.validate(self.doc)
            self.doc["rules"][0]["expected_status"] = 403
            self.assertFalse(validator.is_valid(self.doc))

    def test_cli(self):
        args = [sys.executable, "-m", "authzproof", "matrix", "--spec", str(ROOT / "examples/openapi.json"),
                "--matrix", str(ROOT / "examples/matrix.json")]
        for flags, expected in (([], 0), (["--require-complete"], 1), (["--format", "policy"], 2),
                                (["--format", "policy", "--allow-partial"], 0)):
            result = subprocess.run(args + flags, capture_output=True, text=True)
            self.assertEqual(result.returncode, expected, result.stderr)
            if expected != 2:
                json.loads(result.stdout)


if __name__ == "__main__":
    unittest.main()
