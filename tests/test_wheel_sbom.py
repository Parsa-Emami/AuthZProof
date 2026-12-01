import base64
import csv
import hashlib
import importlib.util
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("wheel_sbom", Path(__file__).resolve().parents[1] / "scripts/wheel_sbom.py")
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class WheelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "synthetic.whl"
        self.prefix = "authzproof-0.1.0.dist-info/"

    def make(self, requirement='PyYAML>=6; extra == "yaml"', missing=None, corrupt=False):
        files = {name: b"synthetic" for name in module.REQUIRED}
        files.update({self.prefix + "METADATA": ("Name: authzproof\nVersion: 0.1.0\nLicense-Expression: MIT\nRequires-Dist: " + requirement + "\n").encode(),
                      self.prefix + "WHEEL": b"Wheel-Version: 1.0\n", self.prefix + "licenses/LICENSE": b"MIT", self.prefix + "licenses/NOTICE.md": b"synthetic"})
        if missing:
            files.pop(missing)
        record = io.StringIO()
        writer = csv.writer(record)
        for name, content in sorted(files.items()):
            digest = base64.urlsafe_b64encode(hashlib.sha256(content).digest()).decode().rstrip("=")
            writer.writerow((name, "sha256=" + digest, len(content)))
        writer.writerow((self.prefix + "RECORD", "", ""))
        files[self.prefix + "RECORD"] = record.getvalue().encode()
        if corrupt:
            files["authzproof/cli.py"] = b"changed"
        with zipfile.ZipFile(self.path, "w") as wheel:
            for name, content in files.items():
                wheel.writestr(name, content)

    def test_core_sbom(self):
        self.make()
        result = module.wheel_sbom(self.path)
        self.assertEqual(result["bomFormat"], "CycloneDX")
        self.assertEqual(result["dependencies"][0]["dependsOn"], [])
        self.assertEqual(result["metadata"]["component"]["hashes"][0]["content"], hashlib.sha256(self.path.read_bytes()).hexdigest())

    def test_required_dependency_refused(self):
        self.make(requirement="unexpected>=1")
        with self.assertRaisesRegex(module.WheelError, "unexpected_core_dependency"):
            module.wheel_sbom(self.path)

    def test_corrupt_record(self):
        self.make(corrupt=True)
        with self.assertRaisesRegex(module.WheelError, "record_mismatch"):
            module.wheel_sbom(self.path)

    def test_missing_schema(self):
        self.make(missing="authzproof/schemas/scope-v1.json")
        with self.assertRaisesRegex(module.WheelError, "missing_core_or_schema"):
            module.wheel_sbom(self.path)
