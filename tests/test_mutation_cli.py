import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MutationCLITests(unittest.TestCase):
    def execute(self, *args):
        return subprocess.run([sys.executable, '-m', 'authzproof', *args], cwd=ROOT,
                              env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')),
                              text=True, capture_output=True, timeout=15)

    def test_labs_and_example(self):
        for args, code in [(('mutation', '--lab', 'fixed'), 0),
                           (('mutation', '--lab', 'vulnerable'), 1),
                           (('mutation', '--fixture', 'examples/mutation.json'), 0)]:
            with self.subTest(args=args):
                result = self.execute(*args)
                self.assertEqual(result.returncode, code, result.stderr)
                report = json.loads(result.stdout)
                self.assertFalse(report['network_requests'])
                self.assertFalse(report['persistent_changes'])

    def test_schema_command(self):
        result = self.execute('schema', 'mutation')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['properties']['mode']['const'], 'synthetic')

    def test_invalid_fixture(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / 'invalid.json'
            fixture.write_text('{"version":"1","version":"1"}', encoding='utf-8')
            result = self.execute('mutation', '--fixture', str(fixture))
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)
