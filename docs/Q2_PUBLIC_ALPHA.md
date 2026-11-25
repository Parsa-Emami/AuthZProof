# Q2 — Audited public alpha preparation

Status: PARTIAL / NO-GO. Authored code MIT; repository private. Baseline 4512f3676393e5b616cef2288cc745aeaaec85c3. Q0/Q1 acceptance, full history review and independent clean installation remain outstanding. No release or visibility change.

| Item | Status / evidence |
| --- | --- |
| Q2-01 history inventory | 9 observed branches; 16 unique reachable commits and their trees; 671 blob entries, 145 distinct blob hashes (600,574 bytes), 66 files at candidate head. All 16 tree responses non-truncated. Tags endpoint unavailable, so this is branch-reachable inventory only. |
| Q2-02 secret screening | No common sensitive filenames in enumerated blob paths (limited to one recorded path per distinct blob in this connector scan). Six pattern families screened on 20 selected current files, zero matches. Not a complete historical content scan; local scanner and five regression tests added. |
| Q2-03 privacy | Manual PII, commit author metadata, issues, comments, PRs, Actions logs/artifacts and deleted/unreachable refs review outstanding. |
| Q2-04 IP | Maintainer must attest origin/rights of all code, examples, assets and historical material. MIT in repository is not proof of title. Employer/customer material must never be published. |
| Q2-05 license | Direct declaration inventory in DEPENDENCY_INVENTORY.md; exact resolved dependency licenses/advisories and provenance outstanding. |
| Q2-06 SBOM | Wheel RECORD/metadata checker and core-only CycloneDX 1.6 generator implemented; four synthetic-wheel tests passed. Actual candidate wheel and full extras/build/CI SBOMs outstanding. |
| Q2-07 packaging | setuptools >=77 for SPDX license expression, license files and source manifest; actual wheel/sdist builds and installed CLI on Linux/macOS/Windows unverified. |
| Q2-08 quickstart | English source/wheel/offline quickstart added; independent execution outstanding. |
| Q2-09 contributions | Contribution and disclosure instructions updated; settings and external reviewer outstanding. |
| Q2-10 alpha preparation | Scope limited to implemented offline capabilities; no claims of live security testing. |
| Q2-11 go/no-go | NO-GO; Q0/Q1 blocked, history/IP/privacy/license and installed artifact evidence incomplete. |
| Q2-12 public release | Not performed; owner approval after audit, effective rules and anonymous clone verification required. |

## Observations 2026-11-25

GitHub metadata confirmed private, MIT, no releases listed; tags endpoint rejected by connector. Current head and both Dependabot heads together enumerate 16 distinct commits. Latest run [45576877376](https://github.com/Parsa-Emami/AuthZProof/actions/runs/45576877376) failed with four null-step jobs. No root cause confirmed. Selected content scan: LICENSE, NOTICE.md, SECURITY.md, CONTRIBUTING.md, pyproject.toml, .github/workflows/ci.yml, .github/dependabot.yml, docs/PUBLIC_RELEASE_PLAN.md, all nine current example files (including JSON/YAML specs), README.md, src/authzproof/cli.py, src/authzproof/scope.py. Pattern families: private key marker, GitHub token, AWS access ID, JWT-like token, credential URI and quoted secret assignment. Zero matches in those 20 files, not a claim of zero secrets in repository. An attempted combined history scan exceeded connector call limits and produced no complete content result.

## Local history scan (trusted full clone)

Fetch all branches/tags in a private owner-controlled full clone. Confirm refs against remote, then run `python scripts/release_audit.py`. The tool inspects content of reachable blobs/commits/tags and historical tree paths from local refs and HEAD, refuses shallow clones, emits object hashes/rule counts/path hashes without raw matched values, and has explicit commit/object/content limits. Exit 0: no patterns matched; 1: findings; 2: error/limit. No result grants public-release authorization. It is heuristic, not a comprehensive secret scanner, and does not scan reflogs, remote-only refs, PR discussions, attachments or release/CI artifacts. Review with an independent established scanner such as Gitleaks, using its documented version and redacted output, and manual PII/IP review. Review false positives privately; rotate exposed credentials first, then remediate history only after explicit owner approval and verify all accessible copies. Do not assume that deleting a current file is sufficient. Keep audit outputs private, including object hashes and any sensitive path references.

## Packaging and SBOM

Follow QUICKSTART.md. Wheel checker verifies required modules/schemas, license files, declared MIT expression, exact RECORD hashes and absence of unconditional dependency declarations; it does not validate every executable byte for safety or verify a digital signature. Generated CycloneDX document covers the core wheel only; optional declarations are properties, not resolved components. Build/test/CI tools, transitive extras, Python/runtime and OS dependencies require separate verified inventories and advisories. Schema validation of the generated SBOM against the official CycloneDX schema and real built artifact verification remain pending.

## Local test evidence

Linux/Python 3.13.5: 9/9 focused synthetic tests passed and compileall succeeded. Tested Git blob hashes: release_audit.py 21dcdd9725e1a3bb6edccab62e540fd7a15904ad; test_release_audit.py 69cb61077b89d94618a75efde1090c4506ece305; wheel_sbom.py 66d3246eee38a6202455dc00de98291ceb9c5d2d; test_wheel_sbom.py 80d2f55fd10ac3831bba8927dd8c7d4873782e3d. These tests used synthetic repositories and wheels only; no full candidate clone, built candidate wheel, real-history local scan or independent acceptance.

## Release decision

Record all remaining approvals for an exact merged commit: full independent Q0 tests, Q1 review for advertised capabilities, full history and remote surface audit, license/IP signoff, resolved dependencies and SBOMs, clean installs, documentation and private vulnerability-reporting workflow, effective required checks and audited owner approval for visibility. Verify anonymous clone and settings after approved transition. No beta/GA, PyPI publication, tag or release until appropriate gates. No live network execution in public alpha.

## Q2-H follow-up

See [Q2-H acceptance](Q2_H_ACCEPTANCE.md). Actual locally built core wheel, identical two-build hashes, RECORD/SBOM, fresh Linux offline install and full 113-test suite now have evidence (one test correction). Full history, IP/privacy/license, complete sdist and final artifact/hosted/independent review remain NO-GO. No public visibility change.
