# Offline candidate builds and cross-platform acceptance

Status: local candidate tooling implemented; final remote SHA, independent operating-system runs, formal SBOM and advisory clearance still NO-GO. Baseline b590a37e0b6086c699f533d9966a2a916636a67b. Actions remediation remains deferred at the owner's request.

## Exact-source candidate builder

Run from a trusted full clone in a reviewed, offline build environment. The tool uses the installed setuptools backend; it does not install tools or fetch packages, and is not a sandbox for untrusted source or backend code. Use an approved patched toolchain and verified local wheelhouse. Keep the output in an ignored private directory; replace FULL_SHA with an actual complete commit ID.

```sh
python scripts/release_build.py --commit FULL_SHA --output private-audit/candidate
```

Create private-audit first; the candidate subdirectory must not already exist. The builder reads the exact Git tree, checks the archive against Git blob hashes, stages only the files in distribution_check.expected_source (ASCII paths only) in new temporary directories, and builds wheel and sdist twice. It verifies source equality, expected membership and wheel RECORD/entry point/licenses. The sdist is verified before normalizing archive order, uid/gid, timestamps, permissions and gzip metadata using the commit's SOURCE_DATE_EPOCH, then checked again. Both builds of each artifact must have identical hashes before output is retained. This addresses observed local timestamp/metadata drift, not universal cross-toolchain reproducibility. Output includes JSON evidence and core SBOM; no public release or signing. Selected committed docs are still subject to privacy and rights review. No untracked files, private reports, remote GitHub metadata or CI files are staged. Archive checks do not establish that generated metadata is safe or that the toolchain is vulnerability-free.

## Actual test and build evidence

The four new unit tests passed. Both reconstructed full check commands returned 0 on Linux/Python 3.13.5: full extras 144/144, core only 134 passed and 10 expected optional skips (YAML, jsonschema and packaging inventory tests). Test scripts and new module blob hashes are recorded in release/OFFLINE_BUILD_EVIDENCE.json. No complete remote clone or exact final-SHA acceptance is claimed.

The builder was exercised end-to-end using a synthetic local Git repository containing the real baseline package files and reconstructed test inputs, with synthetic placeholder documents for the missing root/docs files. The first unnormalized sdist builds differed. After canonicalization, two sdists and two wheels were byte-identical and all source checks passed. The synthetic sdist matches 59 selected fixture source files; it is not the actual full remote sdist and must not be distributed. The updated Wheel contains the actual baseline runtime/schema and packaging inputs: 19 inputs match Git blobs, including 14 runtime/schema files, README, LICENSE, NOTICE, pyproject and MANIFEST.in. README text matches wheel METADATA; the new packaging test extra is present. Wheel SHA-256 5d8ce4c4d16dd7f8309ffccc5f5dfcf0edd4dab542bac1ff3bb28ec76916662f, 28,370 bytes. The wheel was built using the synthetic commit epoch, not the final remote commit. A fresh Linux venv installed that locally verified wheel with --no-index --no-deps; doctor, all four schema commands, positive/negative verification and pip check behaved as expected. No artifact uploaded or published. Full exact candidate sdist and wheel remain required.

## Build-tool advisory triage (2026-11-25)

| Component and observed version | Advisory | State |
| --- | --- | --- |
| pip 25.1.1 | [CVE-2026-1703](https://github.com/advisories/GHSA-6vgw-5pg2-w6jp), low, affected below 26.0 | Update to reviewed patched version |
| pip 25.1.1 | [CVE-2026-13346](https://github.com/advisories/GHSA-qwm4-qh6w-59xr), moderate, affected below 26.2.0 | At least 26.2.0 for these two findings; re-audit current version |
| setuptools 82.0.1 | [GHSA-h35f-9h28-mq5c](https://github.com/pypa/setuptools/security/advisories/GHSA-h35f-9h28-mq5c), moderate, affected through 82.0.1 | Advisory lists no patched version; require independent remediation review |

These are build/install tool findings, not demonstrated AuthZProof runtime vulnerabilities. The local candidate was built from reviewed synthetic inputs with no package downloads; the isolated ASCII allowlist and exact artifact membership verification reduce the identified accidental sdist inclusion risk, but do not patch setuptools or pip. Do not install arbitrary wheels or use untrusted indexes. Do not label these findings fixed. The environment could not resolve public package/schema/advisory hosts, so no pip-audit database query, verified patched-tool installation, or official CycloneDX schema validation was possible. The remaining dependencies, native/vendored tools and CI action graph require comprehensive current advisory and license review. The three findings are not a complete count of CVEs.

Use a separately provisioned, vetted audit environment with an approved pip-audit version. Generate a scope-specific, fully resolved requirements file with exact versions, including transitive dependencies, and execute the audit using its documented offline cache or an approved advisory service. Preserve date, database/source, scope, version, sanitized output and triage. Do not disclose private project identifiers to public advisory services. Recheck known issues before artifact approval. Use CycloneDX CLI's official validation command with the locally verified 1.6 schema/tool; record tool version, schema identity, artifact digest and validation output. No external network operation is performed by AuthZProof core.

## Independent cross-platform runbook

For each Linux, Windows and macOS reviewer: fetch a complete trusted clone, verify commit and all refs, use a reviewed Python >=3.11 and separate clean virtual environments for core and full extras. Provision tools/extras only from reviewed, hashed offline wheels if offline. Run from the repository root. Save the reports outside tracked files. On Linux/macOS:

```sh
python -m venv .venv-core
.venv-core/bin/python scripts/acceptance.py --commit FULL_SHA > private-audit/linux_core.json
python -m venv .venv-extras
# Provision reviewed extras from the offline wheelhouse before this command.
.venv-extras/bin/python scripts/acceptance.py --commit FULL_SHA --require-extras > private-audit/linux_extras.json
```

Use macos_core.json / macos_extras.json on macOS. Windows PowerShell:

```powershell
py -3.13 -m venv .venv-core
.\.venv-core\Scripts\python.exe scripts/acceptance.py --commit FULL_SHA | Set-Content -Encoding utf8NoBOM private-audit/windows_core.json
py -3.13 -m venv .venv-extras
# Provision reviewed extras from the offline wheelhouse before this command.
.\.venv-extras\Scripts\python.exe scripts/acceptance.py --commit FULL_SHA --require-extras | Set-Content -Encoding utf8NoBOM private-audit/windows_extras.json
```

Use PowerShell 7+ for utf8NoBOM. Confirm each process exit code and test counts; keep stderr and environment/version evidence privately. Build and verify final artifacts separately using the above builder, install the verified wheel in a fresh core environment outside the source tree, run doctor, schemas, passing/failing fixtures and pip check. Submit actual evidence for the exact merged SHA to the alpha gate; do not copy Linux results into other platform slots. This runbook is prepared, not independently executed on Windows/macOS.

## Remaining acceptance

Real complete remote source snapshot and final-SHA artifacts; patched/independently reviewed toolchain and full current advisories; formal SBOM schema validation; independent platform and security reviews; owner privacy/IP signoff; protected main and CI when the owner resumes Actions. No merge, public visibility change, tag or release performed.

## Current portability follow-up

The AZP-14 [portability matrix](PORTABILITY.md) and [quickstart](QUICKSTART.md) supersede earlier installation instructions; use AZP-13 reviewed toolchain floors and hash-verified platform-specific locks. Historical artifact results are not acceptance of the current candidate. Full actual clone, patched tools and independent Windows/macOS still required.

## FINAL-04 follow-up

See [release engineering](FINAL_04_RELEASE_ENGINEERING.md) for candidate bundle, installed smoke and explicit unsigned evidence. New hosted candidate verification is not independent reproducibility, reviewed offline toolchain or official SBOM validation.
