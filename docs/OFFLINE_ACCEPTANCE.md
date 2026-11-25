# Offline acceptance — Actions deferred

Date: 2026-11-25. Baseline: aadf8f4b0587de885b8d9b0db23532576d0d724d. Owner requested continuing independent work and deferring Actions. No workflow edits, reruns, merge, release or visibility changes.

## Dependency evidence

Run `python scripts/dependency_evidence.py` in an environment with the test extras installed and approved build tools. packaging>=24,<27 is now an optional test dependency for reproducible requirement parsing. It is not a runtime dependency. The report resolves installed versions and applicable requirement markers for Python/platform, checks all repeated constraints, rejects missing, incompatible, direct-URL and extra-activated requirements rather than silently omitting them, hashes observed license files and separates core/YAML/test/build scopes. It does not install or contact external services. See [observed report](release/LOCAL_DEPENDENCY_EVIDENCE.json). Build scope is limited to declared build tool roots plus pip/packaging metadata; vendored packages and native components require separate inventories.

Observed Linux Python 3.13.5: core zero mandatory packages; YAML one; test seven; build three declared tool roots. PyYAML 6.0.3, jsonschema 4.26.0, attrs 26.1.0, referencing 0.37.0, jsonschema-specifications 2025.9.1 and rpds-py 2026.5.1 report MIT and have license files. packaging 25.0 has a dual-license notice and Apache/BSD license files; pip 25.1.1 and setuptools 82.0.1 report MIT, but their vendored contents need independent review. Native dependencies, Python 3.11 marker differences (typing-extensions), other OS environments, exact source provenance, advisories and official SBOM schema validation remain pending. Public schema download failed in the execution environment. This is an installed-environment inventory, not a completed license/advisory audit or full SBOM.

## Remote surface preliminary screen

Connector returned nine issue records (including PR issue records), eight PR records, eight issue comments, zero inline PR comments and no releases. No matches in returned titles/bodies for screened credential/key/JWT/credential-URI/email and employer-name patterns. Lists were below 100 records. Review bodies, attachments, hidden/deleted content, workflow logs/artifacts, repository settings, tags and all other refs still require review. Not a comprehensive privacy/IP clearance.

Commit metadata for 17 candidate-lineage commits has 33 GitHub noreply email fields and one other email field. Both three-commit Dependabot lineages show four noreply and two other email fields each (overlap with common history; do not sum as distinct people). Non-noreply does not imply a secret or unlawful disclosure. Owner must verify whether these email addresses and authorship may be exposed. No addresses are copied into this report, no history rewrite performed; changing email settings cannot erase existing Git metadata. Owner and independent IP/privacy review still mandatory.

## Local verification

Six new inventory tests passed. Full reconstructed Linux suite: 140 tests, zero errors/failures/skips; scripts/check.py --require-extras returned success before the subsequent core-only run was interrupted by the execution time limit. New Core Only suite is not certified; previous 134-test checkpoint remains historical only. Three locally tested blobs: scripts/dependency_evidence.py 49ddf2e7c0a892dcffc5aae0eb4fe07e666537a3; tests/test_dependency_evidence.py ae97029bad273abd2dcf0b35bba48004e19ae09b; pyproject.toml 3fe23686ffbdd55976bb8093ef8af31d5f5924ff. Packaging metadata changed; rebuild actual final wheel and full sdist. No full Git clone or independent operating-system runs.

## Remaining tasks

Full exact-SHA clean checkout, complete sdist and rebuilt wheel; official CycloneDX validation, resolved vendor/native/CI graph and current advisories; owner rights and commit-email review; independent Windows/macOS and security review. Actions diagnosis and required checks explicitly deferred. PR stack and protection remain blocked until accepted; do not mark public alpha approved.

## Build and QA follow-up

See OFFLINE_BUILD_AND_QA.md and release/OFFLINE_BUILD_EVIDENCE.json. Core-only rerun now completed, 134 passes/10 optional skips; full extras 144/144. The new exact-tree build tool passed synthetic end-to-end reproducibility checks, and updated baseline Wheel inputs and fresh offline Linux install were verified. Full remote sdist and final SHA still pending. Targeted upstream advisory review identifies open pip/setuptools toolchain findings; no comprehensive CVE clearance or official CycloneDX validation. Actions remains deferred.
