from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import importlib.metadata
import json
import re
import stat
import sys
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.tags import sys_tags
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version

MAX_LOCK = 256 * 1024
MAX_WHEEL = 32 * 1024 * 1024
MAX_TOTAL = 128 * 1024 * 1024
MAX_PACKAGES = 100
SHA = re.compile(r'[0-9a-f]{64}')
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.+-]{0,199}\.whl')
SCOPES = ('core', 'yaml', 'test', 'build')


class SupplyError(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise SupplyError(reason)


def read_file(path, limit):
    require(not path.is_symlink() and path.is_file(), 'not_regular_file')
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, 'file_size_limit')
    return data


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate_json_key')
        result[key] = value
    return result


def fields(value, expected):
    require(isinstance(value, dict) and set(value) == set(expected), 'invalid_fields')


def trusted_json(path, expected):
    require(isinstance(expected, str) and SHA.fullmatch(expected), 'invalid_trusted_digest')
    raw = read_file(path, MAX_LOCK)
    require(sha(raw) == expected, 'lock_digest_mismatch')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique)


def roots(project, scope):
    require(scope in SCOPES, 'invalid_scope')
    data = tomllib.loads(project.decode('utf-8'))
    runtime = data['project'].get('dependencies', [])
    require(runtime == [], 'core_dependency_policy_violation')
    if scope == 'build':
        return data['build-system']['requires'] + ['setuptools>=84.1.0', 'pip>=26.2.0', 'packaging>=24,<27']
    return runtime if scope == 'core' else runtime + data['project']['optional-dependencies'][scope]


def require_toolchain(lookup=importlib.metadata.version):
    for name, floor in (('setuptools', '84.1.0'), ('pip', '26.2.0')):
        try:
            current = Version(lookup(name))
        except (importlib.metadata.PackageNotFoundError, ValueError) as exc:
            raise SupplyError('toolchain_unavailable') from exc
        require(current >= Version(floor) and not current.is_prerelease and not current.is_devrelease, 'toolchain_below_security_floor')


def inspect_wheel(raw, filename, tags):
    name, version, _, wheel_tags = parse_wheel_filename(filename)
    require(bool(tags & wheel_tags), 'incompatible_wheel_tag')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = archive.infolist()
        require(len(members) <= 10000 and sum(x.file_size for x in members) <= MAX_TOTAL, 'expanded_wheel_limit')
        names = set()
        for member in members:
            path = member.filename
            mode = stat.S_IFMT(member.external_attr >> 16)
            parts = path.rstrip('/').split('/')
            require(path.isascii() and all(p not in ('', '.', '..') for p in parts) and '\\' not in path and ':' not in path and
                    all(ord(c) >= 32 for c in path) and mode in (0, stat.S_IFREG, stat.S_IFDIR), 'unsafe_wheel_member')
            key = path.rstrip('/').casefold()
            require(key not in names, 'duplicate_wheel_member')
            names.add(key)
            require(not (member.flag_bits & 1), 'encrypted_wheel_member')
        metadata = [x for x in members if x.filename.count('/') == 1 and x.filename.endswith('.dist-info/METADATA')]
        require(len(metadata) == 1 and metadata[0].file_size <= MAX_LOCK, 'invalid_wheel_metadata')
        prefix = metadata[0].filename.rsplit('/', 1)[0] + '/'
        record = prefix + 'RECORD'
        require(record in archive.namelist() and prefix + 'WHEEL' in archive.namelist(), 'missing_wheel_records')
        require(archive.getinfo(record).file_size <= MAX_LOCK, 'record_size_limit')
        listed = {}
        for row in csv.reader(io.StringIO(archive.read(record).decode('utf-8'), newline='')):
            require(len(row) == 3 and row[0] not in listed, 'invalid_record_row')
            listed[row[0]] = row[1:]
        files = {x.filename for x in members if not x.is_dir()}
        require(set(listed) == files and listed[record] == ['', ''], 'record_membership_mismatch')
        for path in sorted(files - {record}):
            data = archive.read(path)
            encoded = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode('ascii').rstrip('=')
            require(listed[path] == ['sha256=' + encoded, str(len(data))], 'record_hash_mismatch')
        msg = BytesParser().parsebytes(archive.read(metadata[0]))
        require(len(msg.get_all('Name', [])) == len(msg.get_all('Version', [])) == 1, 'invalid_metadata_identity')
        require(canonicalize_name(msg['Name']) == name and Version(msg['Version']) == version, 'wheel_identity_mismatch')
        require(len(msg.get_all('Requires-Python', [])) <= 1, 'invalid_python_requirement')
        if msg['Requires-Python']:
            require(SpecifierSet(msg['Requires-Python']).contains(default_environment()['python_full_version'], prereleases=True), 'incompatible_python')
        return name, version, msg.get_all('Requires-Dist', [])


def verify(project, lock, directory, expected):
    project_bytes = read_file(project, MAX_LOCK)
    doc = trusted_json(lock, expected)
    fields(doc, ('version', 'scope', 'project_sha256', 'packages'))
    require(type(doc['version']) is int and doc['version'] == 1 and doc['project_sha256'] == sha(project_bytes), 'project_identity_mismatch')
    requirements = roots(project_bytes, doc['scope'])
    rows = doc['packages']
    require(isinstance(rows, list) and len(rows) <= MAX_PACKAGES, 'package_limit')
    require(directory.is_dir() and not directory.is_symlink(), 'invalid_wheelhouse')
    tags = set(sys_tags())
    packages, names, total = {}, set(), 0
    for row in rows:
        fields(row, ('filename', 'sha256'))
        filename, checksum = row['filename'], row['sha256']
        require(isinstance(filename, str) and NAME.fullmatch(filename) and filename.casefold() not in names, 'invalid_or_duplicate_filename')
        require(isinstance(checksum, str) and SHA.fullmatch(checksum), 'invalid_wheel_digest')
        names.add(filename.casefold())
        raw = read_file(directory / filename, MAX_WHEEL)
        total += len(raw)
        require(total <= MAX_TOTAL and sha(raw) == checksum, 'wheel_digest_or_budget')
        name, version, deps = inspect_wheel(raw, filename, tags)
        require(name not in packages, 'duplicate_distribution')
        packages[name] = (version, deps, checksum)
    require({p.name for p in directory.iterdir()} == {r['filename'] for r in rows}, 'unexpected_wheelhouse_entries')
    environment = dict(default_environment(), extra='')
    seen, pending = set(), list(requirements)
    while pending:
        req = Requirement(pending.pop())
        if req.marker and not req.marker.evaluate(environment):
            continue
        require(not req.url and not req.extras, 'unsupported_dependency')
        name = canonicalize_name(req.name)
        require(name in packages and req.specifier.contains(packages[name][0], prereleases=True), 'missing_or_incompatible_dependency')
        if name not in seen:
            seen.add(name)
            pending.extend(packages[name][1])
    require(seen == packages.keys(), 'unused_distribution')
    return {'version': 1, 'scope': doc['scope'], 'lock_sha256': expected, 'project_sha256': sha(project_bytes),
            'environment': environment, 'packages': len(packages),
            'requirements': [f'{name}=={packages[name][0]} --hash=sha256:{packages[name][2]}' for name in sorted(packages)],
            'integrity_verified': True, 'installed': False, 'public_release_authorized': False,
            'limitation': 'Trusted local lock and wheel bytes only; not provenance, advisory, license or installation approval.'}


def verify_bundle(manifest, directory, expected, commit, tree):
    require(all(isinstance(x, str) and re.fullmatch(r'[0-9a-f]{40}', x) for x in (commit, tree)), 'invalid_git_identity')
    doc = trusted_json(manifest, expected)
    fields(doc, ('version', 'commit', 'tree', 'files'))
    require(type(doc['version']) is int and doc['version'] == 1 and doc['commit'] == commit and doc['tree'] == tree, 'bundle_identity_mismatch')
    require(directory.is_dir() and not directory.is_symlink(), 'invalid_bundle_directory')
    files = doc['files']
    require(isinstance(files, dict) and len(files) == 3, 'invalid_bundle_files')
    require(sum(bool(NAME.fullmatch(n)) for n in files) == 1 and
            sum(bool(re.fullmatch(r'authzproof-[A-Za-z0-9.]+\.tar\.gz', n)) for n in files) == 1 and
            'core-sbom.json' in files, 'invalid_bundle_names')
    require({p.name for p in directory.iterdir()} == set(files), 'unexpected_bundle_entries')
    for name, checksum in files.items():
        require(isinstance(checksum, str) and SHA.fullmatch(checksum), 'invalid_bundle_digest')
        require(sha(read_file(directory / name, MAX_WHEEL)) == checksum, 'bundle_digest_mismatch')
    return {'version': 1, 'commit': commit, 'tree': tree, 'manifest_sha256': expected, 'files': len(files),
            'integrity_verified': True, 'public_release_authorized': False,
            'limitation': 'Byte integrity only; run distribution_check.py and independently validate SBOM and provenance.'}


def main(argv=None):
    parser = argparse.ArgumentParser(description='Verify a separately trusted offline wheelhouse lock')
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[1] / 'pyproject.toml')
    parser.add_argument('--lock', required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--wheelhouse', type=Path)
    mode.add_argument('--bundle', type=Path)
    parser.add_argument('--commit')
    parser.add_argument('--tree')
    parser.add_argument('--sha256', required=True)
    args = parser.parse_args(argv)
    try:
        if args.bundle:
            report = verify_bundle(args.lock, args.bundle, args.sha256, args.commit, args.tree)
        else:
            require(args.commit is None and args.tree is None, 'unexpected_git_identity')
            report = verify(args.project, args.lock, args.wheelhouse, args.sha256)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, zipfile.BadZipFile, RuntimeError) as exc:
        print(json.dumps({'integrity_verified': False, 'public_release_authorized': False,
                          'error': str(exc) if isinstance(exc, SupplyError) else type(exc).__name__}))
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
