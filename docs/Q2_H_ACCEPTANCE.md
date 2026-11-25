# Q2-H — Public alpha acceptance checkpoint

Status: substantial local evidence, still NO-GO for public visibility. The candidate before this change is b1e7f2d2a4e962ade50df5a9d1013a3f56d0005d. See machine-readable [local evidence](release/Q2_H_LOCAL_EVIDENCE.json) and [observed core wheel SBOM](release/Q2_H_CORE_SBOM.json). No new release or tag was created.

| Work item | Evidence / remaining gate | State |
| --- | --- | --- |
| Q2-H01 History screening | 17 branch-reachable trees, 745 entries, 164 unique blob hashes; no matching sensitive filenames. 20 selected historical blobs and 45 reconstructed current files screened against six patterns; no matches. Overlap possible. Full history, tags and remote surfaces remain unaudited. | PARTIAL |
| Q2-H02 IP and privacy | Owner rights/PII attestation and independent review, commit metadata and all remote surfaces. | BLOCKED |
| Q2-H03 Tests | All 12 committed test modules reconstructed and checked against Git blobs; one faulty test repaired. Full extras: 113 pass, zero skip. Core: 109 pass, four expected optional skips; both complete check commands exit 0. | LOCAL PASS; final clone/hosted pending |
| Q2-H04 Packaging | Built baseline core wheel twice with identical SHA-256, exact runtime content; full source distribution requires complete source checkout. | PARTIAL |
| Q2-H05 SBOM | Actual core wheel RECORD/metadata validated and scoped SBOM generated; official CycloneDX schema, resolved extras/build/CI and license/advisory audit pending. | PARTIAL |
| Q2-H06 Independent install | Fresh Linux venv, offline no-deps install, doctor, all four schemas, passing/failing fixture, pip check. Windows/macOS and independent reviewer pending. | LINUX LOCAL PASS |
| Q2-H07 CI and PRs | Latest baseline hosted run 45577670775 failed. Root cause unknown. Stack unmerged. | BLOCKED |
| Q2-H08 Protection | main unprotected; eligible settings and effective checks remain pending. | BLOCKED |
| Q2-H09 Public alpha | Owner-reviewed full audit and gate approval, anonymous clone and effective controls. | NO-GO |

## Actual regression discovered and fixed

The first full run of the candidate's 113 test methods found one error in test_matrix.MatrixTests.test_deterministic_and_stable_ids. After reversing the rules array, the test changed index zero to expected_status=201, which selected a deny rule and correctly failed validation. The fix selects the explicitly named allow rule read-same. No validation rule is relaxed. Git blob before 74e04d757fee84e8562c47845c7ccf245b5f2b3a; after ddd243ed7c43ad31259d64cb04ca0e2b2db77b2c. All 14 matrix tests then pass. Final full checks exit 0 in both extras and core environments. This is not a green hosted run or a full Git checkout.

## Reproduction boundaries

45 files from the baseline were reconstructed locally: all 14 runtime/schema files, 12 test modules, five scripts, nine examples, and five packaging/root metadata files. Git blob hashes matched the baseline for all except the deliberate one-line test correction. This was not a full clone and did not include every documentation/workflow/history file. Full suite and smoke checks ran using actual code on Linux Python 3.13.5; core-only used a fresh virtualenv without optional extras. All four schemas were exercised; schema tests of optional extras ran with zero skips in the full run.

Build used setuptools 82.0.1, pip 25.1.1, SOURCE_DATE_EPOCH=1760000000, no dependency downloads, two builds with generated build/egg-info cleared between them. Wheel size 28,006 bytes, SHA-256 ad508d752d5991684f28c63f892d63342e1e0e1274d32555b4a9956ca8cd5dcc; both byte-identical. Verified all 14 package files exactly against local reconstructed source, and RECORD checked. Installed into new venv using --no-index --no-deps, ran installed CLI outside source tree, all four schema commands, positive/negative fixture and pip check. No real HTTP test. Wheel metadata/README are from baseline; this checkpoint does not certify a wheel built from final documentation commit. No wheel was uploaded, signed or published. Full sdist not built because the reconstructed checkout lacks some tracked documentation; do not distribute an incomplete sdist.

## Remaining owner and reviewer actions

Use a trusted full clone with all refs, review exact commit and run release_audit.py plus independent scanner and manual PII/IP review (keep raw results private). Confirm tags, remote branches, issues/PRs, logs/artifacts and exposed credentials; rotate before history remediation if needed. Re-run full acceptance on final SHA, build actual wheel and complete sdist, validate SBOM against official schema and resolve all dependency licenses/advisories. Obtain independent Windows/macOS/Linux installation and review, green hosted CI, merge stack in order, verify protections, then audited owner approval of public visibility. Do not claim 93/100, production readiness, or release authorization based on these local tests.

## Alpha gate follow-up

See ALPHA_RELEASE_GATE.md and release/ALPHA_GATE_EVIDENCE.json: all 177 enumerated branch-reachable file blobs screened against six patterns, zero matches; all 134 local full-extras tests pass, core check 130 pass plus four expected skips. Prior Wheel source and licenses/entrypoint confirmed. Exact-SHA evidence validator and distribution check implemented. Full history/rights, final sdist, independent installation/review, hosted CI and branch controls remain NO-GO.
