# AuthZProof offline quickstart

**Pre-alpha, MIT-licensed, currently private.** The examples use synthetic data only. No request is sent; status matches are not security proofs. Commands are for a trusted reviewed checkout, not instructions to acquire access to a private repository without permission.

## Requirements

Python 3.11+, Git. Core runtime has no third-party dependency. Python's standard library is sufficient to run from source. Optional YAML and test extras require separately acquired open-source packages. Build requires setuptools >=77; use an approved wheelhouse for offline packaging.

```sh
python -m venv .venv
```

Activate with `source .venv/bin/activate` on Linux/macOS or `.venv\Scripts\Activate.ps1` in PowerShell. Install using `python -m pip install .` from the repo root. This may fetch build dependencies; to run without package acquisition use `PYTHONPATH=src python -m authzproof doctor` (PowerShell: `$env:PYTHONPATH="src"; python -m authzproof doctor`).

## First result

```sh
authzproof doctor
authzproof plan --spec examples/openapi.json --policy examples/policy.json
authzproof verify --spec examples/openapi.json --policy examples/policy.json --observations examples/observations-pass.json
authzproof verify --spec examples/openapi.json --policy examples/policy.json --observations examples/observations-fail.json
authzproof matrix --spec examples/openapi.json --matrix examples/matrix.json
authzproof scope --spec examples/openapi.json --matrix examples/matrix.json
authzproof simulate --spec examples/openapi.json --policy examples/policy.json --fixture examples/transport-pass.json
```

Expected: passing recorded fixture returns 0, intentionally failing fixture returns 1, invalid contract returns 2. The sample matrix deliberately contains unknown expectations. The scope command only reviews an offline plan, not a permission for execution. Simulation is synthetic; no destination or real tokens are accepted.

## Build, validate and install the core wheel

```sh
python -m pip wheel --no-deps . -w dist
```

Choose the exact generated wheel filename in place of WHEEL below. Never substitute an unrelated artifact. In an offline build environment with a vetted setuptools and wheel installed, use `--no-index --no-build-isolation` as well.

```sh
python scripts/wheel_sbom.py dist/WHEEL
python -m venv .wheel-test
```

Activate the new environment, then run `python -m pip install --no-index --no-deps dist/WHEEL` and `authzproof doctor`, `authzproof schema scope` and the passing verification example. Run the installed CLI outside the source checkout with absolute fixture paths to avoid source shadowing. Preserve exact artifact hash, logs, OS and Python version. Do not publish until independent clean installs and release gates pass.

## Verification and contribution

```sh
python scripts/check.py
python -m pip install -e ".[test]"
python scripts/check.py --require-extras
```

See CONTRIBUTING.md, SECURITY.md, Q0_ACCEPTANCE.md, and Q2_PUBLIC_ALPHA.md. Do not share local audit findings, production data, or credentials publicly. This quickstart has not yet been validated as a complete clean-clone installation on all supported platforms.
