import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = dict(os.environ, PYTHONPATH=str(ROOT / "src"))


def run(args, expected=0):
    result = subprocess.run([sys.executable, *args], cwd=ROOT, env=ENV, check=False)
    if result.returncode != expected:
        raise SystemExit(f"Unexpected exit {result.returncode}; expected {expected}: {args}")


def reporting_smoke():
    with tempfile.TemporaryDirectory(prefix="authzproof-report-") as directory:
        fixed = Path(directory) / "fixed.json"
        faulty = Path(directory) / "faulty.json"
        for path, variant, expected in ((fixed, "fixed", 0), (faulty, "vulnerable", 1)):
            with path.open("w", encoding="utf-8") as stream:
                result = subprocess.run([sys.executable, "-m", "authzproof", "orchestration", "--lab", variant],
                                        cwd=ROOT, env=ENV, stdout=stream, check=False)
            if result.returncode != expected:
                raise SystemExit("Unexpected orchestration smoke exit")
            for format in ("json", "sarif", "junit", "html", "evidence"):
                result = subprocess.run([sys.executable, "-m", "authzproof", "report", "--evidence", str(path), "--format", format],
                                        cwd=ROOT, env=ENV, stdout=subprocess.DEVNULL, check=False)
                if result.returncode != expected:
                    raise SystemExit("Unexpected report smoke exit")
        result = subprocess.run([sys.executable, "-m", "authzproof", "report", "--evidence", str(faulty), "--baseline", str(fixed)],
                                cwd=ROOT, env=ENV, stdout=subprocess.DEVNULL, check=False)
        if result.returncode != 1:
            raise SystemExit("Unexpected report comparison smoke exit")


def main():
    parser = argparse.ArgumentParser(description="Run AuthZProof local checks")
    parser.add_argument("--require-extras", action="store_true")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        raise SystemExit("Python 3.11+ required")
    run(["-m", "compileall", "-q", "src"])
    if args.require_extras:
        run(["-c", "import yaml, jsonschema, packaging"])
    run(["scripts/run_tests.py", *(["--require-no-skips"] if args.require_extras else [])])
    run(["-m", "authzproof", "doctor"])
    run(["-m", "authzproof", "schema", "report"])
    reporting_smoke()
    run(["-m", "authzproof", "benchmark", "--help"])
    run(["-m", "authzproof", "schema", "orchestration"])
    run(["-m", "authzproof", "orchestration", "--lab", "fixed"])
    run(["-m", "authzproof", "orchestration", "--lab", "vulnerable"], 1)
    run(["-m", "authzproof", "orchestration", "--manifest", "examples/orchestration.json"])
    run(["-m", "authzproof", "schema", "mutation"])
    run(["-m", "authzproof", "mutation", "--lab", "fixed"])
    run(["-m", "authzproof", "mutation", "--lab", "vulnerable"], 1)
    run(["-m", "authzproof", "mutation", "--fixture", "examples/mutation.json"])
    run(["-m", "authzproof", "schema", "authn"])
    run(["-m", "authzproof", "authn", "--lab"])
    run(["-m", "authzproof", "schema", "semantic"])
    run(["-m", "authzproof", "semantic", "--lab", "fixed"])
    run(["-m", "authzproof", "semantic", "--lab", "vulnerable"], 1)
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
