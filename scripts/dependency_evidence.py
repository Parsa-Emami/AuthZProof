from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as metadata
import json
import platform
import sys
import tomllib
from pathlib import Path

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

MAX_LICENSE_BYTES = 1024 * 1024
MAX_COMPONENTS = 200


class InventoryError(ValueError):
    pass


def license_evidence(dist):
    files = []
    for entry in sorted(dist.files or [], key=str):
        name = str(entry).replace('\\', '/')
        parts = name.split('/')
        if '..' in parts or not any(p.endswith('.dist-info') for p in parts):
            continue
        leaf = parts[-1].lower()
        if not (leaf.startswith(('license', 'copying', 'notice', 'authors')) or 'licenses' in parts):
            continue
        path = Path(dist.locate_file(entry))
        if not path.is_file() or path.is_symlink():
            raise InventoryError('license_file_unavailable')
        with path.open('rb') as stream:
            data = stream.read(MAX_LICENSE_BYTES + 1)
        if len(data) > MAX_LICENSE_BYTES:
            raise InventoryError('license_file_limit')
        files.append({'path': name, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)})
    return files


def inventory(requirements, lookup=metadata.distribution, environment=None):
    env = dict(default_environment() if environment is None else environment, extra='')
    pending = [(Requirement(text), None) for text in requirements]
    components, edges, expanded = {}, {}, set()
    roots = set()
    while pending:
        req, parent = pending.pop(0)
        if req.marker and not req.marker.evaluate(env):
            continue
        if req.url or req.extras:
            raise InventoryError('unsupported_requirement')
        name = canonicalize_name(req.name)
        try:
            dist = lookup(name)
        except metadata.PackageNotFoundError as exc:
            raise InventoryError('missing_dependency:' + name) from exc
        if canonicalize_name(dist.metadata['Name']) != name or not req.specifier.contains(Version(dist.version), prereleases=True):
            raise InventoryError('dependency_version_mismatch:' + name)
        if parent is None:
            roots.add(name)
        else:
            edges[parent].add(name)
        if name in expanded:
            continue
        if len(expanded) >= MAX_COMPONENTS:
            raise InventoryError('component_limit')
        expanded.add(name)
        edges[name] = set()
        components[name] = {'name': name, 'version': dist.version,
                            'license_expression': dist.metadata.get('License-Expression'),
                            'legacy_license': dist.metadata.get('License'),
                            'license_files': license_evidence(dist)}
        pending.extend((Requirement(text), name) for text in (dist.requires or []))
    return {'roots': sorted(roots), 'components': [components[name] for name in sorted(components)],
            'dependencies': {name: sorted(edges[name]) for name in sorted(edges)}}


def report(project_file, lookup=metadata.distribution):
    config = tomllib.loads(project_file.read_text(encoding='utf-8'))
    project = config['project']
    runtime = project.get('dependencies', [])
    optional = project['optional-dependencies']
    return {'version': 1, 'environment': {'python': platform.python_version(), 'platform': platform.system()},
            'project': {'name': project['name'], 'version': project['version'], 'license': project['license']},
            'scopes': {'core': inventory(runtime, lookup),
                       'yaml': inventory(runtime + optional['yaml'], lookup),
                       'test': inventory(runtime + optional['test'], lookup),
                       'build': inventory(config['build-system']['requires'] + ['pip>=26.2.0', 'packaging>=24,<27'], lookup)},
            'limitations': 'Installed metadata and license-file hashes only; vendored metadata is not a resolved vendored graph; no advisory, provenance, legal or cross-platform approval.',
            'public_release_authorized': False}


def main(argv=None):
    parser = argparse.ArgumentParser(description='Offline resolved Python dependency and license-file evidence')
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[1] / 'pyproject.toml')
    args = parser.parse_args(argv)
    try:
        result = report(args.project)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({'error': str(exc) if isinstance(exc, InventoryError) else type(exc).__name__, 'public_release_authorized': False}))
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
