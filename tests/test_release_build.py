import io
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import release_build as module


class ReleaseBuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / 'snapshot'
        self.source.mkdir()
        (self.source / 'README.md').write_bytes(b'approved')
        (self.source / 'private.txt').write_bytes(b'synthetic private fixture')

    def test_staging_excludes_unselected(self):
        stage = self.root / 'stage'
        module.stage_source(self.source, stage, {'README.md': 'unused'})
        self.assertEqual((stage / 'README.md').read_bytes(), b'approved')
        self.assertEqual(list(stage.iterdir()), [stage / 'README.md'])

    def test_missing_source_rejected(self):
        with self.assertRaisesRegex(module.BuildError, 'source_missing'):
            module.stage_source(self.source, self.root / 'stage', {'LICENSE': 'unused'})

    def test_non_ascii_path_rejected(self):
        with self.assertRaisesRegex(module.BuildError, 'non_ascii_distribution_path'):
            module.stage_source(self.source, self.root / 'stage', {'docs/caf\u00e9.md': 'unused'})

    def test_normalization_removes_archive_metadata_drift(self):
        paths = [self.root / f'{i}.tar.gz' for i in range(2)]
        for i, path in enumerate(paths):
            with tarfile.open(path, 'w:gz') as archive:
                member = tarfile.TarInfo('authzproof-0.1.0/README.md')
                member.size = 8
                member.mtime = 100 + i
                member.uid = i
                archive.addfile(member, io.BytesIO(b'approved'))
            module.normalize_sdist(path, 1760000000)
        self.assertEqual(paths[0].read_bytes(), paths[1].read_bytes())
