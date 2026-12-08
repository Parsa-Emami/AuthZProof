# Public Alpha Release Gate

Status: NO-GO. This is the gate for an offline-only pre-alpha/alpha, not the GA gates G01–G14 in RELEASE_GATE.md. Do not enable actual HTTP testing, publish a release/tag or change repository visibility from the output of these tools.

## New evidence (2026-11-25)

Baseline: 597aa344f527af94ab950bf4c77212f7f36a9b3e. The connector returned all 77 current file blobs and all 100 remaining distinct historical file blobs from the previously enumerated branch-reachable trees. Across 18 trees, 822 file entries, 177 distinct blob hashes were screened against six patterns (private-key marker, GitHub token, AWS access ID, JWT-like token, credential URI, quoted secret assignment); zero pattern matches and no failed reads in the completed batches. This is a complete pattern screen of the enumerated file-blob set only, not full raw-object Git verification, a comprehensive secret scanner or an IP/privacy audit. Tag enumeration, other refs, commit messages/author metadata, issues/PR discussion, attachments and Actions artifacts/logs remain outside that evidence. Re-run after every ref change, including this commit, from a trusted full clone, using release_audit.py and an independent redacted scanner. Inspect all public text and rights manually.

All 134 locally reconstructed test methods passed in full-extras mode with zero skips and scripts/check.py --require-extras exit 0. Core-only check exit 0: 130 passed, four expected optional skips. 21 new focused tests: 10 alpha evidence validator and 11 distribution validation tests. Exact Git blobs verified before attaching the new files. Prior actual wheel SHA-256 ad508d752d5991684f28c63f892d63342e1e0e1274d32555b4a9956ca8cd5dcc passed the new source/runtime, license and entry-point checks (14 runtime files), not a final-SHA package. Full final sdist, clean clone and independent platform tests are still pending. See [machine-readable evidence](release/ALPHA_GATE_EVIDENCE.json).

Hosted run [45579256085](https://github.com/Parsa-Emami/AuthZProof/actions/runs/45579256085) failed, four jobs report null steps. Root cause not established. Main unprotected at 45c0571; PR stack and dependency PRs unmerged. Do not bypass these blockers.

## Fifteen evidence slots

| Gate key | Evidence required |
| --- | --- |
| history_secrets | Full fetched refs/history, independent redacted scanner, all exposed credentials rotated, all findings resolved |
| privacy_ip | Owner and independent reviewer confirmation of rights, personal data and all remotely visible surfaces |
| licenses_advisories | Resolved dependencies/build/CI licenses and advisories, notices, approved exceptions |
| artifacts_sbom | Exact merged SHA wheel and complete sdist, install logs, checksums, reproducibility, official SBOM schema validation and resolved inventories |
| independent_security | Independent review of advertised offline features and input/boundary controls, findings triaged and fixed |
| hosted_ci | Exact merged SHA green required checks, actual steps/logs, action pins reviewed |
| merged_protected_main | Stack merged in order, effective protection, no force/deletion bypass; if a private-plan constraint prevents pre-public rules, stop and resolve the approved transition plan before marking pass |
| public_docs | Accurate English docs, synthetic examples, support matrix and confidential disclosure route reviewed |
| owner_approval | Explicit informed owner signoff on exact audited version and irreversible public exposure |
| linux_core / linux_extras | Exact-SHA acceptance reports in separate fresh Linux environments |
| macos_core / macos_extras | Exact-SHA acceptance reports in separate fresh macOS environments |
| windows_core / windows_extras | Exact-SHA acceptance reports in separate fresh Windows environments |

## Local evidence validator

Run from a trusted full repository clone. Create a private-audit directory (already ignored). Replace FULL_SHA with the exact reviewed commit, not a branch name.

```sh
python scripts/alpha_gate.py --commit FULL_SHA --template > private-audit/manifest.json
python scripts/alpha_gate.py --commit FULL_SHA --manifest private-audit/manifest.json
```

Template starts with every check pending and a null digest. Keep it and underlying raw evidence private. For each completed manual review, create a JSON file named GATE.json beside the manifest with exactly version (integer 1), gate, commit, tree, reviewer, reviewed_at (UTC YYYY-MM-DDTHH:MM:SSZ), status (pass) and summary (sanitized actual evidence and references). For the six test slots, use the actual scripts/acceptance.py stdout JSON as GATE.json, not a manual summary. Core mode must run in a genuinely fresh environment without optional extras; extras mode must install and execute them. Retain detailed logs, test counts and independent reviewer evidence separately. Acceptance JSON alone does not establish environment isolation or authenticity. Compute SHA-256 of each exact evidence file; only after review set its manifest slot to status pass and sha256 to that hash. Never synthesize signoffs. A new commit/tree requires new evidence, not editing prior identity fields.

Exit 0 means every slot's structure, identity and hash matched and the package is ready for manual review; exit 1 means missing/failed evidence; exit 2 means invalid input or infrastructure error. Output always has public_release_authorized=false, including on exit 0. No verification of reviewer identities, signatures, external service truth, or actual legal authorization. Treat the local evidence directory and checkout as trusted and protect them from concurrent modification. No release is performed.

## Exact distribution verification

Build wheel and source distribution in a verified clean checkout using reviewed build tools. Build metadata and build environment must be independently reviewed. Use actual exact filenames:

```sh
python scripts/distribution_check.py --commit FULL_SHA --wheel dist/WHEEL --sdist dist/SDIST.tar.gz
```

The checker reads the Git tree, verifies expected package source files by Git blob hash, requires exact runtime Wheel members and license/entry-point files, and uses wheel_sbom.py for RECORD and core SBOM. The sdist must contain the root packaging/license/docs files, tracked Markdown docs, examples, Python scripts/tests and runtime modules/schemas selected by the current MANIFEST.in scope. Missing, modified or unexpected files and unsafe archive members fail closed. Private-audit output and release JSON evidence are not packaged by this sdist policy. Keep any reviewed public release evidence separately. Only the allowlisted setuptools-generated metadata files may be additional members; these files are not certified for semantic safety. No extraction of archives, code execution, signature verification or reproducible-build claim from this checker alone. No automatic release authorization.

## Next action

Do not add another implementation phase to conceal Q0/Q1/Q2 blockers. Obtain a trusted full clone and actual full artifact build, review all refs and remote surfaces/rights, obtain independent checks on three operating systems, validate SBOM/licensing, resolve issue #3 and effective branch controls, then merge PRs with evidence. Obtain explicit audited owner approval and verify anonymous clone and effective rules after a permitted transition. GA remains separate.

Offline acceptance checkpoint: see OFFLINE_ACCEPTANCE.md. Local dependency evidence and preliminary remote-surface screen completed; non-noreply commit email fields require owner review. Full reconstructed 140-test extras check passed; subsequent core-only check interrupted. Final artifacts, independent reviews and full audit remain blocked. Actions deferred by owner; no automatic publication.

Offline build follow-up: see OFFLINE_BUILD_AND_QA.md. Local builder validates exact-tree selected source and requires two identical hashes for each artifact. Synthetic integration passed, actual baseline Wheel inputs and fresh Linux install matched. Full reconstructed suite 144 extras pass; core 134 pass/10 expected skips. Three targeted toolchain findings remain open. Final remote sdist, comprehensive advisory and official SBOM review, independent OS evidence and deferred CI remain mandatory; no release authorization.

AZP-13: offline wheelhouse and bundle integrity controls added, old build tools rejected. Do not interpret structural integrity or minimum version floors as a pass of licenses_advisories, artifacts_sbom or independent_security gates. Final exact artifacts, independent provenance, current comprehensive reviews and CI remain required; see SUPPLY_CHAIN.md.

AZP-15: [final acceptance checkpoint](FINAL_ACCEPTANCE.md) remains NO-GO. The baseline 145-file tree manifest matched GitHub identity, but local reconstruction only matches 22 files. 117 focused extras tests passed; core 91 passes with 26 skips. Current baseline text pattern screen returned zero matches. None of these observations establishes final-SHA slot acceptance; retain all fifteen evidence requirements and independent review. Old toolchain remains blocked, CI deferred, no protected merge or public authorization.

## Current status (FINAL-01C, 2026-12-08)

Repository visibility is already public. Do not mistake observed visibility for an approved or audited transition. The gate still requires owner signoff, independent history/privacy/IP review, protected main and exact merged-SHA artifacts. Prior Linux hosted candidate checks passed; new platform workflow and current candidate remain unverified. See [FINAL-01C](FINAL_01C_RELEASE_READINESS.md). No automatic publication.

## FINAL-03 follow-up

See [FINAL-03 security audit](FINAL_03_SECURITY_AUDIT.md). Redacted history CI and structural dependency advisory comparison are engineering checks only; do not set history_secrets, privacy_ip, licenses_advisories or independent_security to pass automatically.

## FINAL-05 preflight

After independent review, scripts/publication_gate.py combines the existing fifteen structural evidence slots with a separately authenticated evidence manifest digest, exact alpha package version, local fetched main identity, prior stack ancestry and verified bundle content/digest/SBOM/checksum checks. It cannot establish remote protection, actual reviewer identities or signed provenance and never grants release authorization. See [FINAL-05](FINAL_05_PUBLICATION.md).
