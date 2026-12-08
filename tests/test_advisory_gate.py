import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import advisory_gate as gate


class AdvisoryGateTests(unittest.TestCase):
    def setUp(self):
        self.inventory = {"version": 1, "scopes": {"test": {"components": [
            {"name": "synthetic-package", "version": "1.0", "license_expression": "MIT",
             "license_files": [{"sha256": "a" * 64}]}
        ]}}}
        self.audit = {"dependencies": [{"name": "Synthetic_Package", "version": "1.0", "vulns": []}], "fixes": []}

    def report(self):
        return gate.evaluate(self.inventory, self.audit, "test")

    def test_exact_clean_coverage_never_authorizes(self):
        result = self.report()
        self.assertTrue(result["structural_pass"])
        self.assertFalse(result["public_release_authorized"])

    def test_missing_package(self):
        self.audit["dependencies"] = []
        self.assertEqual(self.report()["missing_components"], 1)
        self.assertFalse(self.report()["structural_pass"])

    def test_extra_package(self):
        self.audit["dependencies"].append({"name": "extra", "version": "1", "vulns": []})
        self.assertEqual(self.report()["unexpected_components"], 1)

    def test_version_drift(self):
        self.audit["dependencies"][0]["version"] = "2.0"
        self.assertEqual(self.report()["version_mismatches"], 1)

    def test_skipped_package(self):
        self.audit["dependencies"][0] = {"name": "synthetic-package", "skip_reason": "private reason"}
        result = self.report()
        self.assertEqual(result["skipped_components"], 1)
        self.assertFalse(result["structural_pass"])
        self.assertNotIn("private reason", json.dumps(result))

    def test_vulnerability_blocks_without_leaking_detail(self):
        self.audit["dependencies"][0]["vulns"] = [{"id": "SYNTHETIC-ID", "description": "private detail"}]
        result = self.report()
        self.assertEqual(result["reported_vulnerabilities"], 1)
        self.assertFalse(result["structural_pass"])
        self.assertNotIn("private detail", json.dumps(result))

    def test_duplicate_normalized_name_rejected(self):
        self.audit["dependencies"].append(copy.deepcopy(self.audit["dependencies"][0]))
        with self.assertRaises(gate.EvidenceError):
            self.report()

    def test_missing_license_evidence(self):
        self.inventory["scopes"]["test"]["components"][0]["license_files"] = []
        self.assertEqual(self.report()["components_missing_license_evidence"], 1)
        self.assertFalse(self.report()["structural_pass"])

    def test_fixing_report_rejected(self):
        self.audit["fixes"] = [{"name": "synthetic-package"}]
        with self.assertRaises(gate.EvidenceError):
            self.report()

    def test_duplicate_json_keys_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.json"
            path.write_text('{"dependencies":[],"dependencies":[]}', encoding="utf-8")
            with self.assertRaises(gate.EvidenceError):
                gate.read(path)

    def test_malformed_vulnerability_rejected(self):
        self.audit["dependencies"][0]["vulns"] = ["invalid"]
        with self.assertRaises(gate.EvidenceError):
            self.report()
