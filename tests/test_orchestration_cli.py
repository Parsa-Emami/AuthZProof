import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from authzproof.orchestration import lab_manifest

ROOT = Path(__file__).resolve().parents[1]


class OrchestrationCLITests(unittest.TestCase):
    def execute(self, *args):
        return subprocess.run([sys.executable, '-m', 'authzproof.orchestration', *args], cwd=ROOT,
                              env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')),
                              text=True, capture_output=True, timeout=15)

    def test_cli_workflow(self):
        fixed, faulty = self.execute('--lab', 'fixed'), self.execute('--lab', 'vulnerable')
        self.assertEqual((fixed.returncode, faulty.returncode), (0, 1))
        with tempfile.TemporaryDirectory() as directory:
            base, current, manifest = (Path(directory) / name for name in ('base.json', 'current.json', 'manifest.json'))
            base.write_text(fixed.stdout, encoding='utf-8')
            current.write_text(faulty.stdout, encoding='utf-8')
            manifest.write_text(json.dumps(lab_manifest()), encoding='utf-8')
            self.assertEqual(self.execute('--manifest', str(manifest)).returncode, 0)
            self.assertEqual(self.execute('--verify-evidence', str(base)).returncode, 0)
            self.assertEqual(self.execute('--verify-evidence', str(current)).returncode, 1)
            result = self.execute('--compare', str(base), str(current))
            self.assertEqual(result.returncode, 1)
            self.assertEqual(len(json.loads(result.stdout)['regression_candidates']), 8)
            current.write_text('{"jobs":[],"jobs":[]}', encoding='utf-8')
            result = self.execute('--verify-evidence', str(current))
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)

    @unittest.skipUnless(importlib.util.find_spec('jsonschema'), 'optional test extra not installed')
    def test_manifest_schema(self):
        from jsonschema import Draft202012Validator
        schema = json.loads((ROOT / 'src/authzproof/schemas/orchestration-v1.json').read_text())
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        validator.validate(lab_manifest())
        validator.validate(lab_manifest('vulnerable'))
        invalid = lab_manifest()
        invalid['jobs'][0]['profile'] = 'vulnerable'
        self.assertFalse(validator.is_valid(invalid))
