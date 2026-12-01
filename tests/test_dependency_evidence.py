import importlib.metadata as metadata
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

HAS_PACKAGING = importlib.util.find_spec('packaging') is not None
if HAS_PACKAGING:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
    import dependency_evidence as module


class Distribution:
    def __init__(self, root, name, version, requires=()):
        self.root = root
        self.version = version
        self.metadata = {'Name': name, 'License-Expression': 'MIT'}
        self.requires = list(requires)
        self.files = [Path(name + '.dist-info/licenses/LICENSE')]
        path = root / self.files[0]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'synthetic license')

    def locate_file(self, entry):
        return self.root / entry


@unittest.skipUnless(HAS_PACKAGING, 'optional release inventory tool requires packaging')
class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.items = {'alpha': Distribution(root, 'alpha', '1.0', ['beta>=2', 'missing; extra == "dev"']),
                      'beta': Distribution(root, 'beta', '2.1', ['alpha>=1'])}

    def lookup(self, name):
        if name not in self.items:
            raise metadata.PackageNotFoundError(name)
        return self.items[name]

    def test_resolved_cycle_and_marker(self):
        result = module.inventory(['alpha>=1'], self.lookup)
        self.assertEqual(result['roots'], ['alpha'])
        self.assertEqual(result['dependencies'], {'alpha': ['beta'], 'beta': ['alpha']})
        self.assertEqual(len(result['components']), 2)
        self.assertEqual(len(result['components'][0]['license_files'][0]['sha256']), 64)

    def test_incompatible_transitive_constraint(self):
        self.items['beta'].requires.append('alpha>=9')
        with self.assertRaisesRegex(module.InventoryError, 'version_mismatch'):
            module.inventory(['alpha'], self.lookup)

    def test_missing_required_dependency(self):
        self.items['alpha'].requires.append('missing')
        with self.assertRaisesRegex(module.InventoryError, 'missing_dependency'):
            module.inventory(['alpha'], self.lookup)

    def test_reject_direct_url_and_extra(self):
        for requirement in ('alpha @ https://example.invalid/a.whl', 'alpha[dev]'):
            with self.subTest(requirement=requirement), self.assertRaisesRegex(module.InventoryError, 'unsupported_requirement'):
                module.inventory([requirement], self.lookup)

    def test_empty_core(self):
        self.assertEqual(module.inventory([], self.lookup), {'roots': [], 'components': [], 'dependencies': {}})

    def test_missing_license_file(self):
        dist = self.items['alpha']
        dist.locate_file(dist.files[0]).unlink()
        with self.assertRaisesRegex(module.InventoryError, 'license_file_unavailable'):
            module.inventory(['alpha'], self.lookup)
