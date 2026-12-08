import json
import os
import subprocess
import sys
import tomllib
import unittest
from pathlib import Path

from authzproof import __version__

ROOT = Path(__file__).resolve().parents[1]


class ReleaseVersionTests(unittest.TestCase):
    def cli(self, *args):
        result = subprocess.run([sys.executable, "-m", "authzproof", *args], cwd=ROOT,
                                env=dict(os.environ, PYTHONPATH=str(ROOT / "src")),
                                capture_output=True, encoding="utf-8", timeout=30, check=True)
        return result.stdout

    def test_package_and_cli_version(self):
        with (ROOT / "pyproject.toml").open("rb") as stream:
            project = tomllib.load(stream)["project"]
        self.assertEqual(project["version"], __version__)
        self.assertEqual(self.cli("--version").strip(), __version__)
        self.assertEqual(json.loads(self.cli("doctor"))["version"], __version__)
