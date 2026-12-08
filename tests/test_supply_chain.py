import base64
import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HAS_PACKAGING = importlib.util.find_spec('packaging') is not None
if HAS_PACKAGING:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
    import supply_chain as sc


@unittest.skipUnless(HAS_PACKAGING, 'optional packaging test extra')
class SupplyChainTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.house = self.root / 'wheels'
        self.house.mkdir()
        self.project = self.root / 'pyproject.toml'
        self.project.write_text('[project]\ndependencies=[]\n[project.optional-dependencies]\nyaml=["alpha>=1"]\ntest=["alpha>=1"]\n[build-system]\nrequires=["setuptools>=84.1.0"]\n')
        self.lock = self.root / 'lock.json'
        self.rows = []

    def wheel(self, name, version='1.0', requires=(), tag='py3-none-any', extra=None, identity=None):
        filename = f'{name}-{version}-{tag}.whl'
        path = self.house / filename
        prefix = f'{name}-{version}.dist-info/'
        files = {prefix + 'METADATA': (f'Metadata-Version: 2.1\nName: {identity or name}\nVersion: {version}\n' + ''.join(f'Requires-Dist: {r}\n' for r in requires)).encode(),
                 prefix + 'WHEEL': b'Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n'}
        if extra:
            files[extra] = b'synthetic'
        record = ''.join(f'{n},sha256={base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")},{len(data)}\n' for n, data in files.items())
        files[prefix + 'RECORD'] = (record + prefix + 'RECORD,,\n').encode()
        with zipfile.ZipFile(path, 'w') as archive:
            for n, data in files.items():
                archive.writestr(n, data)
        self.rows.append({'filename': filename, 'sha256': sc.sha(path.read_bytes())})
        return path

    def verify(self, scope='test', checksum=None):
        self.lock.write_text(json.dumps({'version': 1, 'scope': scope, 'project_sha256': sc.sha(self.project.read_bytes()), 'packages': self.rows}))
        return sc.verify(self.project, self.lock, self.house, checksum or sc.sha(self.lock.read_bytes()))

    def test_core_empty(self):
        report = self.verify('core')
        self.assertEqual(report['packages'], 0)
        self.assertTrue(report['integrity_verified'])
        self.assertFalse(report['public_release_authorized'])

    def test_closed_graph_and_markers(self):
        self.wheel('alpha', requires=['beta>=2', 'missing; extra == "dev"'])
        self.wheel('beta', '2.0', ['alpha>=1'])
        result = self.verify()
        self.assertEqual(result['packages'], 2)
        self.assertTrue(result['requirements'][1].startswith('beta==2.0 --hash=sha256:'))

    def test_missing_dependency(self):
        self.wheel('alpha', requires=['beta>=2'])
        with self.assertRaisesRegex(sc.SupplyError, 'missing_or_incompatible'):
            self.verify()

    def test_incompatible_dependency(self):
        self.wheel('alpha', requires=['beta>=2'])
        self.wheel('beta')
        with self.assertRaisesRegex(sc.SupplyError, 'missing_or_incompatible'):
            self.verify()

    def test_unused_dependency(self):
        self.wheel('alpha')
        self.wheel('beta')
        with self.assertRaisesRegex(sc.SupplyError, 'unused_distribution'):
            self.verify()

    def test_hash_mismatch(self):
        path = self.wheel('alpha')
        path.write_bytes(path.read_bytes() + b'tampered')
        with self.assertRaisesRegex(sc.SupplyError, 'wheel_digest'):
            self.verify()

    def test_untrusted_lock(self):
        with self.assertRaisesRegex(sc.SupplyError, 'lock_digest_mismatch'):
            self.verify('core', '0'*64)

    def test_project_drift(self):
        self.verify('core')
        checksum = sc.sha(self.lock.read_bytes())
        self.project.write_text(self.project.read_text() + '\n')
        with self.assertRaisesRegex(sc.SupplyError, 'project_identity_mismatch'):
            sc.verify(self.project, self.lock, self.house, checksum)

    def test_unexpected_file(self):
        (self.house / 'unknown.txt').write_text('synthetic')
        with self.assertRaisesRegex(sc.SupplyError, 'unexpected_wheelhouse'):
            self.verify('core')

    def test_unsafe_member(self):
        self.wheel('alpha', extra='../synthetic.txt')
        with self.assertRaisesRegex(sc.SupplyError, 'unsafe_wheel_member'):
            self.verify()

    def test_metadata_identity(self):
        self.wheel('alpha', identity='beta')
        with self.assertRaisesRegex(sc.SupplyError, 'wheel_identity_mismatch'):
            self.verify()

    def test_incompatible_tag(self):
        self.wheel('alpha', tag='cp27-cp27m-win32')
        with self.assertRaisesRegex(sc.SupplyError, 'incompatible_wheel_tag'):
            self.verify()

    def test_direct_url_rejected(self):
        self.wheel('alpha', requires=['beta @ https://example.invalid/beta.whl'])
        with self.assertRaisesRegex(sc.SupplyError, 'unsupported_dependency'):
            self.verify()

    def test_duplicate_distribution(self):
        self.wheel('alpha')
        self.wheel('alpha', '2.0')
        with self.assertRaisesRegex(sc.SupplyError, 'duplicate_distribution'):
            self.verify()

    def test_core_dependency_rejected(self):
        self.project.write_text(self.project.read_text().replace('dependencies=[]', 'dependencies=["alpha"]'))
        with self.assertRaisesRegex(sc.SupplyError, 'core_dependency_policy'):
            self.verify('core')

    def test_toolchain_floor(self):
        self.wheel('setuptools', '82.0.1')
        self.wheel('pip', '25.1.1')
        self.wheel('packaging', '25.0')
        with self.assertRaisesRegex(sc.SupplyError, 'missing_or_incompatible'):
            self.verify('build')

    def test_build_lock(self):
        self.wheel('setuptools', '84.1.0')
        self.wheel('pip', '26.2.0')
        self.wheel('packaging', '25.0')
        self.assertEqual(self.verify('build')['packages'], 3)

    def test_record_mismatch(self):
        path = self.wheel('alpha')
        with zipfile.ZipFile(path, 'a') as archive:
            archive.writestr('unrecorded.py', 'synthetic')
        self.rows[0]['sha256'] = sc.sha(path.read_bytes())
        with self.assertRaisesRegex(sc.SupplyError, 'record_membership_mismatch'):
            self.verify()

    def test_record_hash(self):
        path = self.wheel('alpha')
        with zipfile.ZipFile(path) as archive:
            files = {n: archive.read(n) for n in archive.namelist()}
        files['alpha-1.0.dist-info/WHEEL'] += b'changed'
        with zipfile.ZipFile(path, 'w') as archive:
            for n, data in files.items():
                archive.writestr(n, data)
        self.rows[0]['sha256'] = sc.sha(path.read_bytes())
        with self.assertRaisesRegex(sc.SupplyError, 'record_hash_mismatch'):
            self.verify()

    def bundle(self):
        files = {}
        for name in ('authzproof-0.1.0-py3-none-any.whl', 'authzproof-0.1.0.tar.gz', 'core-sbom.json'):
            data = b'synthetic artifact bytes'
            (self.house / name).write_bytes(data)
            files[name] = sc.sha(data)
        self.lock.write_text(json.dumps({'version': 1, 'commit': 'a'*40, 'tree': 'b'*40, 'files': files}))
        return sc.sha(self.lock.read_bytes())

    def test_bundle_integrity(self):
        checksum = self.bundle()
        result = sc.verify_bundle(self.lock, self.house, checksum, 'a'*40, 'b'*40)
        self.assertTrue(result['integrity_verified'])
        self.assertFalse(result['public_release_authorized'])
        (self.house / 'core-sbom.json').write_bytes(b'changed')
        with self.assertRaisesRegex(sc.SupplyError, 'bundle_digest_mismatch'):
            sc.verify_bundle(self.lock, self.house, checksum, 'a'*40, 'b'*40)

    def test_bundle_identity(self):
        checksum = self.bundle()
        with self.assertRaisesRegex(sc.SupplyError, 'bundle_identity_mismatch'):
            sc.verify_bundle(self.lock, self.house, checksum, 'c'*40, 'b'*40)

    def test_installed_toolchain_floor(self):
        versions = {'pip': '26.2.0', 'setuptools': '84.1.0'}
        sc.require_toolchain(versions.__getitem__)
        versions['setuptools'] = '82.0.1'
        with self.assertRaisesRegex(sc.SupplyError, 'toolchain_below_security_floor'):
            sc.require_toolchain(versions.__getitem__)

    def test_unstable_toolchain_rejected(self):
        versions = {'pip': '27.0.dev0', 'setuptools': '84.1.0'}
        with self.assertRaisesRegex(sc.SupplyError, 'toolchain_below_security_floor'):
            sc.require_toolchain(versions.__getitem__)
