import copy
import importlib.util
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('snapshot_verify', ROOT / 'scripts/snapshot_verify.py')
sv = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sv)


class SnapshotVerifyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.directory = self.root / 'snapshot'
        self.directory.mkdir()
        self.files = {'README.md': b'demo\n', 'src/a.py': b'pass\n', 'src.txt': b'synthetic\n'}
        for name, data in self.files.items():
            p = self.directory / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        self.entries = [{'path': n, 'mode': '100644', 'sha': sv.oid('blob', d)} for n, d in self.files.items()]
        self.tree = sv.tree_identity(self.entries)[0]
        self.commit = 'a' * 40
        self.manifest = {'version': 1, 'commit': self.commit, 'tree': self.tree, 'entries': self.entries}

    def verify(self):
        return sv.verify(self.manifest, self.directory, self.commit, self.tree)

    def test_complete(self):
        result = self.verify()
        self.assertTrue(result['complete_snapshot'])
        self.assertEqual(result['matched_files'], 3)
        self.assertFalse(result['public_release_authorized'])

    def test_missing_changed_extra(self):
        (self.directory / 'README.md').unlink()
        (self.directory / 'src/a.py').write_bytes(b'changed')
        (self.directory / 'extra.txt').write_bytes(b'synthetic')
        result = self.verify()
        self.assertEqual(result['missing'], ['README.md'])
        self.assertEqual(result['changed'], ['src/a.py'])
        self.assertEqual(result['extra'], ['extra.txt'])
        self.assertEqual(result['matched_files'], 1)
        self.assertFalse(result['complete_snapshot'])

    def test_manifest_tampering(self):
        self.entries[0]['sha'] = '0' * 40
        with self.assertRaisesRegex(sv.SnapshotError, 'tree_hash_mismatch'):
            self.verify()

    def test_identity_mismatch(self):
        with self.assertRaisesRegex(sv.SnapshotError, 'manifest_identity_mismatch'):
            sv.verify(self.manifest, self.directory, 'b' * 40, self.tree)

    def test_path_rejection(self):
        for name in ('../escape', 'a/../b', '/a', 'a\\b', 'a//b', 'NUL.txt', 'a/.git/x', 'a.', 'C:/file'):
            with self.subTest(name=name), self.assertRaises(sv.SnapshotError):
                sv.tree_identity([{'path': name, 'mode': '100644', 'sha': 'a' * 40}])

    def test_collision_and_duplicate(self):
        for name in ('README.md', 'readme.md', 'src', 'src/A.py', 'src/a.py/child'):
            with self.subTest(name=name), self.assertRaises(sv.SnapshotError):
                sv.tree_identity(self.entries + [{'path': name, 'mode': '100644', 'sha': 'a' * 40}])

    def test_unsupported_mode(self):
        for mode in ('120000', '160000', '40000'):
            with self.subTest(mode=mode), self.assertRaises(sv.SnapshotError):
                sv.tree_identity([{'path': 'a', 'mode': mode, 'sha': 'a' * 40}])

    def test_symlink(self):
        link = self.directory / 'link'
        try:
            link.symlink_to(self.directory / 'src', target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest('symlink creation unavailable on this platform')
        self.assertEqual(self.verify()['unsafe'], ['link'])
        self.assertFalse(self.verify()['complete_snapshot'])

    def test_duplicate_json(self):
        path = self.root / 'manifest.json'
        path.write_text('{"version":1,"version":1}', encoding='utf-8')
        with self.assertRaisesRegex(sv.SnapshotError, 'duplicate_json_key'):
            sv.read_manifest(path)

    @unittest.skipUnless(shutil.which('git'), 'Git required for independent tree check')
    def test_tree_matches_git(self):
        subprocess.run(['git', 'init', '-q', str(self.directory)], check=True)
        subprocess.run(['git', '-C', str(self.directory), '-c', 'core.autocrlf=false', 'add', '--all'], check=True)
        tree = subprocess.check_output(['git', '-C', str(self.directory), 'write-tree'], text=True).strip()
        self.assertEqual(tree, self.tree)

    def test_cli(self):
        path = self.root / 'manifest.json'
        path.write_text(json.dumps(self.manifest), encoding='utf-8')
        argv = ['--manifest', str(path), '--directory', str(self.directory), '--commit', self.commit, '--tree', self.tree]
        from contextlib import redirect_stdout
        from io import StringIO
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(sv.main(argv), 0)
        self.assertTrue(json.loads(out.getvalue())['complete_snapshot'])
        (self.directory / 'README.md').unlink()
        with redirect_stdout(StringIO()):
            self.assertEqual(sv.main(argv), 1)
        with redirect_stdout(StringIO()):
            self.assertEqual(sv.main(argv[:-1] + ['0' * 40]), 2)
