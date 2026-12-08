# Preliminary dependency and license inventory

This is a declaration inventory from pyproject.toml and .github/workflows/ci.yml, not a resolved SBOM or a completed license audit.

| Scope | Declared component | Requirement | License / status |
| --- | --- | --- | --- |
| Authored code | AuthZProof | 0.1.0 | MIT repository license; owner IP signoff pending |
| Core runtime | Python standard library | >=3.11 | Python distribution license review required for any bundled interpreter; interpreter not bundled |
| Optional YAML | PyYAML | >=6.0.2,<7 | Exact resolved license and notices pending |
| Test extras | PyYAML | >=6.0.2,<7 | Exact resolved license and notices pending |
| Test extras | jsonschema | >=4.23,<5 | Exact resolved and transitive licenses pending |
| Test extras | packaging | >=24,<27 | Exact resolved and transitive licenses pending |
| Build | setuptools | >=84.1.0 | Exact resolved version/license and build inventory pending |
| CI | actions/checkout | v7 (3d3c42e5aac5ba805825da76410c181273ba90b1) | Exact pin verified; license and transitive audit pending |
| CI | actions/setup-python | v7 (6d4fd22b20465ccc0f7354476588e8df7c9ca0e0) | Exact pin verified; license and transitive audit pending |

No mandatory third-party Python runtime package declared. Do not infer exact dependency versions from ranges or assume all dependencies inherit MIT. Review installed distribution metadata, package license files, transitive graphs, advisory status and source provenance for each environment. Capture exact tool versions, artifact SHA-256 and SBOM per scope. Optional packages must remain optional; no paid account or external service required for core use. Core wheel SBOM generator is separate from full extras/build/CI inventory. No fabricated version, license approval, CVE result or signed artifact.

## Observed local versions for Q2-H

Python 3.13.5, setuptools 82.0.1, pip 25.1.1. Full test environment: PyYAML 6.0.3, jsonschema 4.26.0, attrs 26.1.0, referencing 0.37.0, jsonschema-specifications 2025.9.1 and rpds-py 2026.5.1. These are observed installations, not a complete lockfile or reviewed license/advisory graph. The baseline core wheel has no unconditional third-party dependency and installed with --no-deps; see release/Q2_H_CORE_SBOM.json. Exact resolved full-environment license verification remains pending.

## Offline resolved inventory

See [observed Linux dependency metadata and license-file hashes](release/LOCAL_DEPENDENCY_EVIDENCE.json) and OFFLINE_ACCEPTANCE.md. Optional test tooling now includes packaging>=24,<27 for marker/version checks. No core dependency. Installed Python 3.13.5 test closure: seven packages; build roots: three. Vendor/native, cross-platform, provenance, official SBOM validation and current advisories remain outstanding.

## Toolchain advisory follow-up

See OFFLINE_BUILD_AND_QA.md for three verified advisory findings applicable to observed pip 25.1.1 and setuptools 82.0.1. No patches or comprehensive advisory clearance claimed. Build staging and exact artifact source checks are additional controls, not a substitute for reviewed updated tooling.

AZP-13 follow-up: setuptools>=84.1.0 and pip>=26.2.0 minimum for reviewed findings; earlier installed inventory is historical. New supply_chain.py verifies separately trusted scope-specific lock, wheel bytes, applicable dependency closure and strict RECORD. No real approved wheelhouse or complete advisory/license/vendor clearance yet. See SUPPLY_CHAIN.md.


## AZP-FINAL-01B hosted observations

On 2026-12-01, candidate `30593222d192641b4d943e095533db5221cf27de`, push jobs [142527959109](https://github.com/Parsa-Emami/AuthZProof/actions/runs/46614504782/job/142527959109) (Python 3.11) and [142527959561](https://github.com/Parsa-Emami/AuthZProof/actions/runs/46614504782/job/142527959561) (Python 3.13) resolved PyYAML 6.0.4, attrs 26.1.0, jsonschema 4.26.0, jsonschema-specifications 2025.9.1, packaging 26.4, referencing 0.37.0 and rpds-py 2026.9.1; Python 3.11 additionally installed typing-extensions 4.16.0. Both hosted runners were 2.338.2 and both extras suites passed 296 tests without skips. These are observed runtime/test installations, not a complete locked environment, build-tool or transitive action inventory. Dependabot alerts API was not accessible via the connector; advisory clearance and independent license/provenance review remain pending. New CI runs pip check for installed dependency consistency; that is not an advisory scan.

## FINAL-03 observed hosted dependencies (2026-12-08)

FINAL-02 exact baseline `c167924c80fe2a127f5692b9b39c49eb683715a4`: Linux 3.13 extras job [147352706273](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48030128947/job/147352706273) installed PyYAML 6.0.4, attrs 26.1.0, jsonschema 4.26.0, jsonschema-specifications 2025.9.1, packaging 26.4, referencing 0.37.0 and rpds-py 2026.9.1. Linux 3.11 job [147352706822](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48030128947/job/147352706822) additionally installed typing-extensions 4.16.0. Both passed 308 tests. These are exact observed test installations, not a complete build/CI/vendored inventory or current advisory clearance. The build inventory now enforces the existing pip floor and packaging bounds. See [FINAL-03](FINAL_03_SECURITY_AUDIT.md) for independent advisory and license evidence requirements.
