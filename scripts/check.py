import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = dict(os.environ, PYTHONPATH=str(ROOT / "src"))


def run(args, expected=0):
    result = subprocess.run([sys.executable, *args], cwd=ROOT, env=ENV, check=False)
    if result.returncode != expected:
        raise SystemExit(f"Unexpected exit {result.returncode}; expected {expected}: {args}")


def main():
    if sys.version_info < (3, 11):
        raise SystemExit("Python 3.11+ required")
    run(["-m", "compileall", "-q", "src"])
    run(["-m", "unittest", "discover", "-s", "tests", "-v"])
    run(["-m", "authzproof", "doctor"])
    matrix = ["-m", "authzproof", "matrix", "--spec", "examples/openapi.json", "--matrix", "examples/matrix.json"]
    run(matrix)
    run(matrix + ["--require-complete"], 1)
    run(matrix + ["--format", "policy", "--allow-partial"])
    run(["-m", "authzproof", "schema", "scope"])
    run(["-m", "authzproof", "scope", "--spec", "examples/openapi.json", "--matrix", "examples/matrix.json"])
    common = ["--spec", "examples/openapi.json", "--policy", "examples/policy.json"]
    run(["-m", "authzproof", "simulate", *common, "--fixture", "examples/transport-pass.json"])
    run(["-m", "authzproof", "simulate", *common, "--fixture", "examples/transport-fail.json"], 1)
    run(["-m", "authzproof", "plan", *common, "--format", "json"])
    run(["-m", "authzproof", "verify", *common, "--observations", "examples/observations-pass.json", "--format", "sarif"])
    run(["-m", "authzproof", "verify", *common, "--observations", "examples/observations-fail.json"], 1)


if __name__ == "__main__":
    main()
