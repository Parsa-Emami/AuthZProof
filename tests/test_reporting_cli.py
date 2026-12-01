import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from authzproof import orchestration as orch

ROOT = Path(__file__).resolve().parents[1]


class ReportingCLITests(unittest.TestCase):
    def execute(self, *args):
        return subprocess.run([sys.executable, '-m', 'authzproof.reporting', *args], cwd=ROOT,
                              env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')), capture_output=True, text=True, timeout=15)

    def test_cli_formats_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as directory:
            fixed, faulty = (Path(directory) / name for name in ('fixed.json', 'faulty.json'))
            fixed.write_text(json.dumps(orch.run(orch.lab_manifest())), encoding='utf-8')
            faulty.write_text(json.dumps(orch.run(orch.lab_manifest('vulnerable'))), encoding='utf-8')
            for format in ('json', 'sarif', 'junit', 'html', 'evidence'):
                for path, code in ((fixed, 0), (faulty, 1)):
                    with self.subTest(format=format, code=code):
                        result = self.execute('--evidence', str(path), '--format', format)
                        self.assertEqual(result.returncode, code, result.stderr)
                        self.assertTrue(result.stdout)
            result = self.execute('--evidence', str(faulty), '--baseline', str(fixed))
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)['comparison']['regression_candidates'], 8)

    def test_cli_invalid_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'invalid.json'
            path.write_text('{"jobs":[],"jobs":[]}', encoding='utf-8')
            result = self.execute('--evidence', str(path), '--format', 'html')
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, '')
            self.assertNotIn('Traceback', result.stderr)
