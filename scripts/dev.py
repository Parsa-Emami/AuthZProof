from __future__ import annotations

import importlib.metadata as metadata
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRAS = ('PyYAML', 'jsonschema', 'packaging')


def source_environment(root, inherited=None):
    env = dict(os.environ if inherited is None else inherited)
    for key in tuple(env):
        if key.upper() in ('PYTHONPATH', 'PYTHONHOME', 'PYTHONSTARTUP', 'PYTHONINSPECT', 'PYTHONIOENCODING', 'PYTHONUTF8', 'PYTHONNOUSERSITE'):
            del env[key]
    env.update(PYTHONPATH=str(root / 'src'), PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONNOUSERSITE='1')
    return env


def doctor():
    extras = {}
    for name in EXTRAS:
        try:
            extras[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            extras[name] = None
    return {'version': 1, 'python': platform.python_version(), 'platform': platform.system(),
            'implementation': platform.python_implementation(), 'python_supported': sys.version_info >= (3, 11),
            'git_available': shutil.which('git') is not None, 'optional_distributions': extras,
            'network_requests': False, 'release_authorized': False}


def main(argv=None, root=ROOT):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args in (['-h'], ['--help']):
        print('Usage: python scripts/dev.py doctor | cli ARG... | check [--require-extras] | acceptance ARG...')
        return 0 if args else 2
    if sys.version_info < (3, 11):
        print('Python 3.11 or newer required', file=sys.stderr)
        return 2
    command, rest = args[0], args[1:]
    if command == 'doctor' and not rest:
        print(json.dumps(doctor(), sort_keys=True))
        return 0
    if command == 'cli' and rest:
        target = ['-m', 'authzproof', *rest]
    elif command == 'check' and rest in ([], ['--require-extras']):
        target = ['scripts/check.py', *rest]
    elif command == 'acceptance' and rest:
        target = ['scripts/acceptance.py', *rest]
    else:
        print('Invalid developer command; use --help', file=sys.stderr)
        return 2
    try:
        result = subprocess.run([sys.executable, '-X', 'utf8', *target], cwd=root,
                                env=source_environment(root), check=False)
    except KeyboardInterrupt:
        return 130
    except OSError:
        print('Unable to launch local Python process', file=sys.stderr)
        return 2
    return result.returncode if result.returncode >= 0 else 128 - result.returncode


if __name__ == '__main__':
    raise SystemExit(main())
