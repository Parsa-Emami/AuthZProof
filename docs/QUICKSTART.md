# Quickstart — source mode and verified installation

Status: pre-alpha; private MIT-licensed source. Use a trusted complete checkout. All example inputs are synthetic. Python 3.11+ is the declared minimum; current focused AZP-14 evidence is Linux CPython 3.13.5 only.

## Run without installing anything

From the checkout root:

```sh
python scripts/dev.py doctor
python scripts/dev.py cli doctor
python scripts/dev.py cli verify --spec examples/openapi.json --policy examples/policy.json --observations examples/observations-pass.json
python scripts/dev.py cli verify --spec examples/openapi.json --policy examples/policy.json --observations examples/observations-fail.json
python scripts/dev.py cli orchestration --lab fixed
python scripts/dev.py cli orchestration --lab vulnerable
```

The failing example and vulnerable lab intentionally return 1. Exit 2 indicates invalid input or infrastructure error. The launcher selects the current interpreter, uses the checkout root as cwd, sets UTF-8 and absolute source path, and passes argv without a shell. Use absolute paths for files outside the checkout. No package installation or activation is performed. See [CLI reference](CLI_REFERENCE.md).

## Dedicated virtual environment

Linux/macOS:

```sh
python3 -m venv .venv
.venv/bin/python scripts/dev.py doctor
.venv/bin/python scripts/dev.py check
```

Windows PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe scripts/dev.py doctor
.\.venv\Scripts\python.exe scripts/dev.py check
```

Use an installed supported interpreter; replace 3.13 with the target version. No PowerShell activation or execution policy change is necessary. Optional packages are not automatically installed. For extras or build tools, follow [supply-chain verification](SUPPLY_CHAIN.md), with separately vetted wheelhouse and trusted lock digest per scope and platform. Do not fall back to an unverified package index. Build requires reviewed setuptools>=84.1.0 and pip>=26.2.0 under the current policy; newer versions still require advisory review.

## Install a verified candidate wheel

No final release wheel is currently approved. The following is the procedure for a future independently reviewed exact-commit artifact. Run distribution and bundle checks per [supply-chain guide](SUPPLY_CHAIN.md) before installation. In a dedicated clean environment with reviewed pip, create a requirements file with the actual verified version and independently authenticated SHA-256:

```text
authzproof==0.1.0a1 --hash=sha256:TRUSTED_WHEEL_SHA256
```

Replace the placeholder with the actual hash. Place only the reviewed project wheel in a trusted local directory. Use absolute paths and install in an OS-enforced offline environment:

```sh
python -m pip --isolated install --no-index --only-binary=:all: --find-links PATH_TO_VERIFIED_WHEELS --require-hashes --no-deps -r PATH_TO_REQUIREMENTS
python -m pip check
```

Here python must be the dedicated environment's interpreter, not the system interpreter. Use quoted paths containing spaces. From a directory outside the source checkout (and without PYTHONPATH pointing into the checkout), run `python -m authzproof doctor`, `python -m authzproof schema report`, and `python -m authzproof orchestration --lab fixed`. Test the failing variant and absolute fixture paths as well. To uninstall from that same environment, use `python -m pip uninstall authzproof` then verify `python -m pip show authzproof` reports not found; remove the dedicated environment manually if no longer needed. Source-mode use needs no uninstall; stop the dashboard and remove only the checkout if appropriate. Never delete shared system Python or a shared environment.

## Acceptance and reporting

```sh
python scripts/dev.py check
python scripts/dev.py check --require-extras
python scripts/dev.py acceptance --commit FULL_SHA --require-extras
```

The extras run requires vetted optional dependencies and Git. FULL_SHA must be the actual 40-character commit ID. These commands are runbook instructions, not proof of completed tests on every platform. See [portability](PORTABILITY.md), [reporting](REPORTING.md) and [alpha gate](ALPHA_RELEASE_GATE.md).
