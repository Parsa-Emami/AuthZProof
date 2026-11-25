import base64
import csv
import hashlib
import io
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import distribution_check as check
from wheel_sbom import REQUIRED


class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "synthetic.tar.gz"
        self.files = {"README.md": b"synthetic", "docs/guide.md": b"guide"}
        self.expected = {name: check.blob_hash(data) for name, data in self.files.items()}

    def make(self, files, unsafe=None):
        with tarfile.open(self.path, "w:gz") as archive:
            for name, data in {**files, "PKG-INFO": b"metadata", "setup.cfg": b"config"}.items():
                member = tarfile.TarInfo("authzproof-0.1.0/" + name)
                member.size = len(data)
                archive.addfile(member, io.BytesIO(data))
            if unsafe:
                member = tarfile.TarInfo("authzproof-0.1.0/" + unsafe)
                member.type = tarfile.SYMTYPE
                member.linkname = "../outside"
                archive.addfile(member)

    def test_exact_sdist(self):
        self.make(self.files)
        self.assertEqual(check.verify_sdist(self.path, self.expected)["matched_source_files"], 2)

    def test_missing_file(self):
        self.make({"README.md": self.files["README.md"]})
        with self.assertRaisesRegex(check.DistributionError, "missing_source"):
            check.verify_sdist(self.path, self.expected)

    def test_modified_file(self):
        self.make({**self.files, "README.md": b"changed"})
        with self.assertRaisesRegex(check.DistributionError, "source_mismatch"):
            check.verify_sdist(self.path, self.expected)

    def test_unexpected_file(self):
        self.make({**self.files, "private-audit/report.json": b"synthetic"})
        with self.assertRaisesRegex(check.DistributionError, "unexpected_sdist_file"):
            check.verify_sdist(self.path, self.expected)

    def test_symlink_rejected(self):
        self.make(self.files, "link")
        with self.assertRaisesRegex(check.DistributionError, "unsupported_sdist_entry"):
            check.verify_sdist(self.path, self.expected)

    def test_noncanonical_paths(self):
        for name in ("../secret", "a//b", "a/./b", "C:/file", "/absolute", "a\\b"):
            with self.subTest(name=name), self.assertRaises(check.DistributionError):
                check.safe_name(name)

    def test_selection(self):
        for name in ("README.md", "docs/guide.md", "examples/test.json", "scripts/check.py", "src/authzproof/schemas/scope-v1.json"):
            self.assertTrue(check.selected(name))
        for name in (".github/workflows/ci.yml", "private-audit/report.json", "docs/release/evidence.json", "src/authzproof/__pycache__/core.pyc"):
            self.assertFalse(check.selected(name))


class WheelSourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "synthetic.whl"
        self.prefix = "authzproof-0.1.0.dist-info/"
        self.runtime = {name: b"synthetic runtime" for name in REQUIRED}
        self.expected = {"src/" + name: check.blob_hash(data) for name, data in self.runtime.items()}
        self.expected.update({"LICENSE": check.blob_hash(b"MIT"), "NOTICE.md": check.blob_hash(b"notice")})

    def make(self, altered=None, extra=None, entry=b"[console_scripts]\nauthzproof = authzproof.cli:main\n"):
        files = dict(self.runtime)
        if altered:
            files[altered] = b"changed but internally consistent"
        if extra:
            files[extra] = b"synthetic"
        files.update({self.prefix + "METADATA": b"Name: authzproof\nVersion: 0.1.0\nLicense-Expression: MIT\n",
                      self.prefix + "WHEEL": b"Wheel-Version: 1.0\n", self.prefix + "licenses/LICENSE": b"MIT",
                      self.prefix + "licenses/NOTICE.md": b"notice", self.prefix + "entry_points.txt": entry,
                      self.prefix + "top_level.txt": b"authzproof\n"})
        record = io.StringIO()
        writer = csv.writer(record)
        for name, content in sorted(files.items()):
            digest = base64.urlsafe_b64encode(hashlib.sha256(content).digest()).decode().rstrip("=")
            writer.writerow((name, "sha256=" + digest, len(content)))
        writer.writerow((self.prefix + "RECORD", "", ""))
        files[self.prefix + "RECORD"] = record.getvalue().encode()
        with zipfile.ZipFile(self.path, "w") as archive:
            for name, content in files.items():
                archive.writestr(name, content)

    def test_exact_wheel(self):
        self.make()
        self.assertEqual(check.verify_wheel(self.path, self.expected)["matched_runtime_files"], len(self.runtime))

    def test_consistent_record_does_not_hide_modified_source(self):
        self.make(altered="authzproof/cli.py")
        with self.assertRaisesRegex(check.DistributionError, "wheel_source_mismatch"):
            check.verify_wheel(self.path, self.expected)

    def test_unexpected_wheel_file(self):
        self.make(extra="synthetic.pth")
        with self.assertRaisesRegex(check.DistributionError, "unexpected_wheel_members"):
            check.verify_wheel(self.path, self.expected)

    def test_entry_point_mismatch(self):
        self.make(entry=b"[console_scripts]\nauthzproof = synthetic:main\n")
        with self.assertRaisesRegex(check.DistributionError, "wheel_entry_point_mismatch"):
            check.verify_wheel(self.path, self.expected)
