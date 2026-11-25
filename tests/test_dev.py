import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('dev', ROOT / 'scripts/dev.py')
dev = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dev)


class DeveloperTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'source space é'
        self.root.mkdir()

    def test_source_env(self):
        inherited = {'PythonPath': 'wrong', 'PYTHONHOME': 'wrong', 'PYTHONINSPECT': '1', 'Path': 'keep'}
        env = dev.source_environment(self.root, inherited)
        self.assertEqual(env['PYTHONPATH'], str(self.root / 'src'))
        self.assertEqual(env['PYTHONUTF8'], '1')
        self.assertEqual(env['PYTHONIOENCODING'], 'utf-8')
        self.assertEqual(env['PYTHONNOUSERSITE'], '1')
        self.assertEqual(env['Path'], 'keep')
        self.assertNotIn('PythonPath', env)
        self.assertNotIn('PYTHONHOME', env)
        self.assertIn('PythonPath', inherited)

    def test_doctor(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(dev.main(['doctor']), 0)
        result = json.loads(output.getvalue())
        self.assertTrue(result['python_supported'])
        self.assertFalse(result['network_requests'])
        self.assertFalse(result['release_authorized'])
        self.assertEqual(set(result['optional_distributions']), set(dev.EXTRAS))

    def test_cli_argv_and_cwd(self):
        with patch.object(dev.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1)) as run:
            self.assertEqual(dev.main(['cli', 'report', '--evidence', 'a b.json'], self.root), 1)
        self.assertEqual(run.call_args.args[0], [sys.executable, '-X', 'utf8', '-m', 'authzproof', 'report', '--evidence', 'a b.json'])
        self.assertEqual(run.call_args.kwargs['cwd'], self.root)
        self.assertFalse(run.call_args.kwargs['check'])
        self.assertNotIn('shell', run.call_args.kwargs)

    def test_check_and_acceptance(self):
        with patch.object(dev.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)) as run:
            self.assertEqual(dev.main(['check', '--require-extras'], self.root), 0)
            self.assertEqual(run.call_args.args[0][-2:], ['scripts/check.py', '--require-extras'])
            self.assertEqual(dev.main(['acceptance', '--commit', 'a'*40], self.root), 0)
            self.assertEqual(run.call_args.args[0][-3:], ['scripts/acceptance.py', '--commit', 'a'*40])

    def test_invalid_commands(self):
        with patch.object(dev.subprocess, 'run') as run, contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            for args in ([], ['doctor', 'extra'], ['cli'], ['check', '--unknown'], ['shell'], ['acceptance']):
                self.assertEqual(dev.main(args, self.root), 2)
            run.assert_not_called()

    def test_interruption_and_launch_failure(self):
        with patch.object(dev.subprocess, 'run', side_effect=KeyboardInterrupt):
            self.assertEqual(dev.main(['check'], self.root), 130)
        with patch.object(dev.subprocess, 'run', side_effect=OSError), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(dev.main(['check'], self.root), 2)

    def test_real_child_unicode_checkout(self):
        package = self.root / 'src/authzproof'
        package.mkdir(parents=True)
        (package / '__init__.py').write_text('', encoding='utf-8')
        (package / '__main__.py').write_text('import sys, os\nassert sys.argv[1:] == ["a b", "é"]\nassert sys.flags.utf8_mode == 1\nassert os.environ["PYTHONIOENCODING"] == "utf-8"\nraise SystemExit(7)\n', encoding='utf-8')
        with patch.dict(os.environ, {'PYTHONPATH': 'untrusted-other-path', 'PYTHONHOME': 'untrusted-other-home'}):
            self.assertEqual(dev.main(['cli', 'a b', 'é'], self.root), 7)

    def test_real_check_exit(self):
        scripts = self.root / 'scripts'
        scripts.mkdir()
        (scripts / 'check.py').write_text('import sys\nassert sys.argv[1:] == ["--require-extras"]\nraise SystemExit(4)\n', encoding='utf-8')
        self.assertEqual(dev.main(['check', '--require-extras'], self.root), 4)
