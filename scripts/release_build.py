from __future__ import annotations

import argparse
import gzip
import importlib.metadata
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tarfile
from pathlib import Path

from acceptance import AcceptanceError, extract_snapshot, git, verify_snapshot
from distribution_check import DistributionError, expected_source, verify_sdist, verify_wheel


class BuildError(RuntimeError):
    pass


def stage_source(snapshot, stage, expected):
    stage.mkdir()
    for name in sorted(expected):
        if not name.isascii():
            raise BuildError('non_ascii_distribution_path')
        source, target = snapshot / name, stage / name
        if not source.is_file() or source.is_symlink():
            raise BuildError('source_missing')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def invoke_backend(stage, dest, method, epoch):
    env = dict(os.environ)
    for key in ('PYTHONPATH', 'PYTHONHOME', 'PYTHONSTARTUP', 'PYTHONINSPECT'):
        env.pop(key, None)
    env.update(PYTHONNOUSERSITE='1', SOURCE_DATE_EPOCH=epoch, PIP_NO_INDEX='1')
    code = ('import sys; from setuptools import build_meta; '
            'print(getattr(build_meta, sys.argv[1])(sys.argv[2]))')
    result = subprocess.run([sys.executable, '-c', code, method, str(dest)],
                            cwd=stage, env=env, stdout=sys.stderr, stderr=sys.stderr,
                            timeout=180, check=False)
    if result.returncode:
        raise BuildError('backend_failed')
    files = list(dest.iterdir())
    suffix = '.whl' if method == 'build_wheel' else '.tar.gz'
    if len(files) != 1 or not files[0].is_file() or files[0].is_symlink() or not files[0].name.endswith(suffix):
        raise BuildError('unexpected_backend_output')
    return files[0]


def normalize_sdist(path, epoch):
    target = path.with_name(path.name + '.normalized')
    with tarfile.open(path, 'r:gz') as source, target.open('xb') as output:
        with gzip.GzipFile(filename='', mode='wb', fileobj=output, mtime=int(epoch)) as compressed:
            with tarfile.open(fileobj=compressed, mode='w', format=tarfile.PAX_FORMAT) as archive:
                for member in sorted(source.getmembers(), key=lambda item: item.name):
                    entry = tarfile.TarInfo(member.name)
                    entry.type = member.type
                    entry.size = member.size
                    entry.mode = 0o755 if member.isdir() or member.mode & 0o111 else 0o644
                    entry.mtime = int(epoch)
                    if member.isfile():
                        with source.extractfile(member) as stream:
                            archive.addfile(entry, stream)
                    else:
                        archive.addfile(entry)
    target.replace(path)


def build(repo, commit, output):
    try:
        from supply_chain import SupplyError, require_toolchain
    except ImportError as exc:
        raise BuildError('reviewed_packaging_tool_required') from exc
    try:
        require_toolchain()
    except SupplyError as exc:
        raise BuildError(str(exc)) from exc
    tree, expected = expected_source(repo, commit)
    epoch = git(repo, 'show', '-s', '--format=%ct', commit)
    if not epoch.isdecimal() or not 315532800 <= int(epoch) <= 4294967295:
        raise BuildError('invalid_source_date_epoch')
    output = output.resolve()
    if output.exists():
        raise BuildError('output_already_exists')
    if not output.parent.is_dir():
        raise BuildError('output_parent_missing')
    with tempfile.TemporaryDirectory(prefix='authzproof-build-') as tmp:
        root = Path(tmp)
        archive = root / 'snapshot.tar'
        with archive.open('wb') as stream:
            result = subprocess.run(['git', '-C', str(repo), '-c', 'core.autocrlf=false', '-c', 'core.eol=lf', 'archive', '--format=tar', commit],
                                    stdout=stream, stderr=subprocess.PIPE, timeout=30, check=False)
        if result.returncode:
            raise BuildError('git_archive_failed')
        snapshot = root / 'snapshot'
        snapshot.mkdir()
        extract_snapshot(archive, snapshot)
        verify_snapshot(repo, commit, snapshot)
        reports, artifacts = {}, []
        for method, checker in (('build_sdist', verify_sdist), ('build_wheel', verify_wheel)):
            runs = []
            for index in range(2):
                stage = root / f'{method}-source-{index}'
                dest = root / f'{method}-output-{index}'
                dest.mkdir()
                stage_source(snapshot, stage, expected)
                path = invoke_backend(stage, dest, method, epoch)
                checked = checker(path, expected)
                if method == 'build_sdist':
                    normalize_sdist(path, epoch)
                    checked = checker(path, expected)
                runs.append((path, checked))
            first, second = runs
            if first[0].name != second[0].name:
                raise BuildError('artifact_name_drift')
            reports[method] = {**first[1], 'filename': first[0].name,
                               'second_sha256': second[1]['sha256'],
                               'byte_reproducible': first[1]['sha256'] == second[1]['sha256']}
            artifacts.append(first[0])
        if not all(item['byte_reproducible'] for item in reports.values()):
            raise BuildError('artifact_reproducibility_mismatch')
        evidence = {'version': 1, 'commit': commit, 'tree': tree,
                    'source_date_epoch': int(epoch), 'selected_source_files': len(expected),
                    'setuptools': importlib.metadata.version('setuptools'),
                    'python': sys.version.split()[0], 'artifacts': reports,
                    'release_authorized': False, 'scope': 'local candidate build; no advisory or independent approval'}
        output.mkdir()
        try:
            for path in artifacts:
                shutil.copyfile(path, output / path.name)
            (output / 'build-evidence.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
        except OSError:
            shutil.rmtree(output)
            raise
        return evidence


def main(argv=None):
    parser = argparse.ArgumentParser(description='Build and verify local candidate artifacts from exact Git snapshot')
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--commit', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = build(args.repo.resolve(), args.commit, args.output)
    except (BuildError, AcceptanceError, DistributionError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({'release_authorized': False, 'error': type(exc).__name__, 'reason': str(exc)}))
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
