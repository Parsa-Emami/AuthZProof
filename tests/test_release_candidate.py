import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import release_candidate as module


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.project = {"name": "authzproof", "version": "0.1.0", "requires-python": ">=3.11",
                        "license": "MIT", "optional-dependencies": {"yaml": [], "test": []}}
        self.wheel = self.root / "authzproof-0.1.0-py3-none-any.whl"
        self.files = {self.wheel.name: "a" * 64, "authzproof-0.1.0.tar.gz": "b" * 64,
                      "core-sbom.json": "c" * 64}

    def wheel_fixture(self, version="0.1.0", tag="py3-none-any"):
        with zipfile.ZipFile(self.wheel, "w") as archive:
            archive.writestr("authzproof-0.1.0.dist-info/METADATA",
                             f"Name: authzproof\nVersion: {version}\nRequires-Python: >=3.11\n"
                             "License-Expression: MIT\nProvides-Extra: yaml\nProvides-Extra: test\n")
            archive.writestr("authzproof-0.1.0.dist-info/WHEEL", f"Root-Is-Purelib: true\nTag: {tag}\n")

    def test_metadata_matches_project(self):
        self.wheel_fixture()
        module.metadata_check(self.wheel, self.project)

    def test_metadata_version_drift(self):
        self.wheel_fixture(version="0.2.0")
        with self.assertRaises(module.CandidateError):
            module.metadata_check(self.wheel, self.project)

    def test_nonportable_tag_rejected(self):
        self.wheel_fixture(tag="cp313-cp313-win_amd64")
        with self.assertRaises(module.CandidateError):
            module.metadata_check(self.wheel, self.project)

    def test_manifest_exact_files(self):
        result = module.manifest("a"*40, "b"*40, self.files)
        self.assertEqual(result["files"], self.files)
        self.assertEqual(result["commit"], "a"*40)

    def test_manifest_rejects_unexpected_member(self):
        self.files["extra.txt"] = "d"*64
        with self.assertRaises(module.CandidateError):
            module.manifest("a"*40, "b"*40, self.files)

    def test_manifest_rejects_bad_digest(self):
        self.files["core-sbom.json"] = "not a hash"
        with self.assertRaises(module.CandidateError):
            module.manifest("a"*40, "b"*40, self.files)

    def test_manifest_rejects_traversal(self):
        self.files["../" + self.wheel.name] = self.files.pop(self.wheel.name)
        with self.assertRaises(module.CandidateError):
            module.manifest("a"*40, "b"*40, self.files)

    def test_existing_output_is_rejected_before_build(self):
        with self.assertRaises(module.CandidateError):
            module.candidate(self.root, "a"*40, self.root)
