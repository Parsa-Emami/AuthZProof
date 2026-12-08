import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import publication_gate as gate


class PublicationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bundle = self.root / "bundle"
        self.bundle.mkdir()
        self.commit, self.tree = "a" * 40, "b" * 40
        self.files = {}
        for name in gate.FILES:
            raw = ("synthetic " + name).encode()
            (self.bundle / name).write_bytes(raw)
            self.files[name] = hashlib.sha256(raw).hexdigest()
        self.manifest = self.root / "manifest.json"
        self.sums = self.root / "SHA256SUMS"
        self.sums.write_bytes("".join(f"{v}  {k}\n" for k, v in sorted(self.files.items())).encode())
        self.doc = {"version": 1, "commit": self.commit, "tree": self.tree, "files": self.files}
        self.save()

    def save(self):
        raw = json.dumps(self.doc).encode()
        self.manifest.write_bytes(raw)
        self.digest = hashlib.sha256(raw).hexdigest()

    def check(self):
        return gate.bundle_check(self.bundle, self.commit, self.tree, self.manifest, self.digest, self.sums)

    def test_exact_bundle(self):
        self.assertEqual(self.check(), self.doc)

    def test_tampered_artifact(self):
        (self.bundle / gate.WHEEL).write_bytes(b"changed")
        with self.assertRaisesRegex(gate.PublicationError, "trusted_digest_mismatch"):
            self.check()

    def test_untrusted_manifest(self):
        self.digest = "0" * 64
        with self.assertRaisesRegex(gate.PublicationError, "trusted_digest_mismatch"):
            self.check()

    def test_changed_commit(self):
        self.doc["commit"] = "c" * 40
        self.save()
        with self.assertRaisesRegex(gate.PublicationError, "bundle_identity_mismatch"):
            self.check()

    def test_extra_asset(self):
        (self.bundle / "unexpected.txt").write_bytes(b"extra")
        with self.assertRaisesRegex(gate.PublicationError, "bundle_membership_mismatch"):
            self.check()

    def test_wrong_version(self):
        old = "authzproof-0.1.0-py3-none-any.whl"
        self.files[old] = self.files.pop(gate.WHEEL)
        self.save()
        with self.assertRaises(gate.alpha_gate.GateError):
            self.check()

    def test_checksum_drift(self):
        self.sums.write_bytes(b"wrong")
        with self.assertRaisesRegex(gate.PublicationError, "checksum_file_mismatch"):
            self.check()

    def test_stale_main_blocks_before_evidence(self):
        with patch.object(gate, "git", return_value="c"*40):
            with self.assertRaisesRegex(gate.PublicationError, "not_fetched_origin_main"):
                gate.evaluate(self.root, self.commit, self.commit, self.commit, None, None, None, None, None, None)

    def test_history_failure_blocks_before_evidence(self):
        with patch.object(gate, "git", return_value=self.commit), patch.object(gate, "integrated", return_value={"passed": False}):
            with self.assertRaisesRegex(gate.PublicationError, "integrated_history_failed"):
                gate.evaluate(self.root, self.commit, self.commit, self.commit, None, None, None, None, None, None)
