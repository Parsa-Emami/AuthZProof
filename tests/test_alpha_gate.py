import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import alpha_gate as gate

COMMIT = "a" * 40
TREE = "b" * 40


class AlphaGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest = gate.template(COMMIT, TREE)

    def proof(self, name):
        common = {"version": 1, "commit": COMMIT, "tree": TREE}
        if name in gate.MANUAL:
            return {**common, "gate": name, "reviewer": "Synthetic reviewer", "reviewed_at": "2026-01-01T00:00:00Z",
                    "status": "pass", "summary": "Synthetic evidence only"}
        platform, extras = gate.TESTS[name]
        names = ["optional_dependencies", "full_check"] if extras else ["full_check"]
        return {**common, "utc": "2026-01-01T00:00:00+00:00", "python": "3.13.5", "platform": platform,
                "require_extras": extras, "snapshot": "git_archive", "passed": True,
                "steps": [{"name": n, "exit_code": 0} for n in names]}

    def add(self, name, proof=None):
        raw = json.dumps(self.proof(name) if proof is None else proof).encode()
        (self.root / (name + ".json")).write_bytes(raw)
        self.manifest["checks"][name] = {"status": "pass", "sha256": hashlib.sha256(raw).hexdigest()}

    def report(self):
        return gate.evaluate(self.manifest, self.root, COMMIT, TREE)

    def test_template_no_go(self):
        report = self.report()
        self.assertEqual(report["remaining"], 15)
        self.assertFalse(report["public_release_authorized"])

    def test_all_evidence_never_authorizes(self):
        for name in gate.GATES:
            self.add(name)
        report = self.report()
        self.assertEqual(report["decision"], "ready_for_manual_review")
        self.assertEqual(report["remaining"], 0)
        self.assertFalse(report["public_release_authorized"])

    def test_hash_mismatch(self):
        self.add("history_secrets")
        (self.root / "history_secrets.json").write_text("{}")
        self.assertEqual(self.report()["checks"][0]["reason"], "evidence_digest_mismatch")

    def test_wrong_candidate(self):
        self.add("history_secrets", {**self.proof("history_secrets"), "commit": "c" * 40})
        self.assertEqual(self.report()["checks"][0]["reason"], "proof_identity_mismatch")

    def test_missing_gate(self):
        self.manifest["checks"].pop("owner_approval")
        with self.assertRaises(gate.GateError):
            self.report()

    def test_wrong_platform_or_extras(self):
        for key, value in (("platform", "Linux"), ("require_extras", False), ("passed", False)):
            with self.subTest(key=key):
                self.add("windows_extras", {**self.proof("windows_extras"), key: value})
                self.assertEqual(self.report()["evidence_present"], 0)

    def test_bool_exit_code_rejected(self):
        proof = self.proof("linux_core")
        proof["steps"][0]["exit_code"] = False
        self.add("linux_core", proof)
        self.assertEqual(self.report()["evidence_present"], 0)

    def test_duplicate_keys(self):
        path = self.root / "duplicate.json"
        path.write_text('{"version":1,"version":1}')
        with self.assertRaises(gate.GateError):
            gate.read_document(path)

    def test_missing_file_and_future_review(self):
        self.add("history_secrets")
        (self.root / "history_secrets.json").unlink()
        self.assertEqual(self.report()["evidence_present"], 0)
        self.add("owner_approval", {**self.proof("owner_approval"), "reviewed_at": "9999-01-01T00:00:00Z"})
        self.assertEqual(self.report()["evidence_present"], 0)

    def test_proof_reuse(self):
        self.add("owner_approval", self.proof("privacy_ip"))
        self.assertEqual(self.report()["evidence_present"], 0)
