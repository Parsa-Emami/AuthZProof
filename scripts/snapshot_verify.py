from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
from pathlib import Path

OID = re.compile(r'[0-9a-f]{40}')
PART = re.compile(r'[A-Za-z0-9_.-]{1,200}')
RESERVED = {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)), *(f'LPT{i}' for i in range(1, 10))}
MAX_ENTRIES = 5000
MAX_FILE = 32 * 1024 * 1024
MAX_TOTAL = 64 * 1024 * 1024
MAX_MANIFEST = 2 * 1024 * 1024


class SnapshotError(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise SnapshotError(reason)


def oid(kind, data):
    return hashlib.sha1(f'{kind} {len(data)}\0'.encode('ascii') + data, usedforsecurity=False).hexdigest()


def valid_oid(value):
    return isinstance(value, str) and OID.fullmatch(value) is not None


def parts(name):
    require(isinstance(name, str) and 0 < len(name) <= 1024, 'invalid_path')
    names = name.split('/')
    require(len(names) <= 32 and all(PART.fullmatch(p) and p not in ('.', '..') and p.lower() != '.git' and not p.endswith('.') and p.split('.')[0].upper() not in RESERVED for p in names), 'invalid_path')
    return names


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate_json_key')
        result[key] = value
    return result


def read_manifest(path):
    require(path.is_file() and not path.is_symlink(), 'invalid_manifest_file')
    with path.open('rb') as stream:
        data = stream.read(MAX_MANIFEST + 1)
    require(len(data) <= MAX_MANIFEST, 'manifest_size_limit')
    return json.loads(data.decode('utf-8'), object_pairs_hook=unique)


def tree_identity(entries):
    require(isinstance(entries, list) and 0 < len(entries) <= MAX_ENTRIES, 'invalid_entry_count')
    root, seen, paths = {}, {}, {}
    for row in entries:
        require(isinstance(row, dict) and set(row) == {'path', 'mode', 'sha'}, 'invalid_entry')
        name, mode, sha = row['path'], row['mode'], row['sha']
        segments = parts(name)
        require(mode in ('100644', '100755') and valid_oid(sha), 'invalid_blob')
        branch = root
        for i, segment in enumerate(segments):
            prefix = '/'.join(segments[:i + 1])
            key = prefix.casefold()
            require(key not in seen or seen[key] == prefix, 'case_collision')
            seen[key] = prefix
            if i == len(segments) - 1:
                require(segment not in branch, 'duplicate_or_conflicting_path')
                branch[segment] = (mode, sha)
            else:
                branch = branch.setdefault(segment, {})
                require(isinstance(branch, dict), 'duplicate_or_conflicting_path')
        paths[name] = sha
    def hash_tree(node):
        chunks = []
        for name, item in sorted(node.items(), key=lambda pair: pair[0] + ('/' if isinstance(pair[1], dict) else '')):
            mode, sha = ('40000', hash_tree(item)) if isinstance(item, dict) else item
            chunks.append(f'{mode} {name}\0'.encode('ascii') + bytes.fromhex(sha))
        return oid('tree', b''.join(chunks))
    return hash_tree(root), paths


def verify(manifest, directory, expected_commit, expected_tree):
    require(valid_oid(expected_commit) and valid_oid(expected_tree), 'invalid_expected_identity')
    require(isinstance(manifest, dict) and set(manifest) == {'version', 'commit', 'tree', 'entries'}, 'invalid_manifest')
    require(type(manifest['version']) is int and manifest['version'] == 1 and manifest['commit'] == expected_commit and manifest['tree'] == expected_tree, 'manifest_identity_mismatch')
    tree, expected = tree_identity(manifest['entries'])
    require(tree == expected_tree, 'tree_hash_mismatch')
    require(directory.is_dir() and not directory.is_symlink(), 'invalid_snapshot_directory')
    actual, unsafe, changed, total, count = set(), [], [], 0, 0
    def fail_walk(error):
        raise error
    for root, dirs, files in os.walk(directory, followlinks=False, onerror=fail_walk):
        for name in sorted(dirs + files):
            count += 1
            require(count <= MAX_ENTRIES * 2, 'snapshot_entry_limit')
            path = Path(root) / name
            relative = path.relative_to(directory).as_posix()
            mode = path.lstat().st_mode
            if stat.S_ISDIR(mode) and not path.is_symlink():
                continue
            if not stat.S_ISREG(mode) or path.is_symlink():
                unsafe.append(relative)
                if name in dirs:
                    dirs.remove(name)
                continue
            actual.add(relative)
            if relative not in expected:
                continue
            with path.open('rb') as stream:
                data = stream.read(MAX_FILE + 1)
            total += len(data)
            require(len(data) <= MAX_FILE and total <= MAX_TOTAL, 'snapshot_byte_limit')
            if oid('blob', data) != expected[relative]:
                changed.append(relative)
    missing = sorted(expected.keys() - actual)
    extra = sorted(actual - expected.keys())
    matched = len(expected) - len(missing) - len(changed)
    complete = not (missing or extra or unsafe or changed)
    return {'version': 1, 'commit': expected_commit, 'tree': expected_tree, 'tree_manifest_verified': True,
            'expected_files': len(expected), 'matched_files': matched, 'missing': missing, 'extra': extra,
            'unsafe': sorted(unsafe), 'changed': sorted(changed), 'complete_snapshot': complete,
            'public_release_authorized': False,
            'limitation': 'File bytes and Git tree manifest only; no commit-object, history, checkout mode, test or provenance certification.'}


def main(argv=None):
    parser = argparse.ArgumentParser(description='Check reconstructed source bytes against an independently obtained Git tree identity')
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--tree', required=True)
    args = parser.parse_args(argv)
    try:
        result = verify(read_manifest(args.manifest), args.directory, args.commit, args.tree)
    except (SnapshotError, OSError, ValueError, TypeError, RecursionError) as exc:
        print(json.dumps({'complete_snapshot': False, 'public_release_authorized': False, 'error': str(exc) if isinstance(exc, SnapshotError) else type(exc).__name__}))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result['complete_snapshot'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
