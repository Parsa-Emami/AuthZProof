# AuthZProof — Evidence-led OSS quality roadmap

Target: 93/100 on the maintainer's weighted engineering rubric (aspirational, not measured), OpenSSF Scorecard >=9/10 as a separate aspiration, and independently reproducible evidence. Never equate planned features or a private branch with a released product. Do not fabricate community/adoption metrics. All criteria below are targets, not current scores.

| Dimension | Weight | Required evidence | Work package |
| --- | ---: | --- | --- |
| Architecture and code | 12 | Documented stable contracts, reviewed boundaries, bounded parsing, clean lint/type checks and ADRs | AZP-02–05, AZP-13 |
| Core functionality | 15 | Reproducible authorized synthetic lab positive/negative controls and honest coverage | AZP-03–10 |
| Security/threat model | 15 | Independent review; zero untriaged exploitable high/critical findings; no secrets/public scope escape | AZP-04–08, AZP-13 |
| Tests | 10 | >=85% measured branch coverage for security-sensitive logic, parser fuzz/property tests, mutation baseline with surviving mutants triaged | AZP-13 |
| Reliability/recovery | 8 | Deterministic replay, faults/cancellation, bounded resource usage and recovery evidence | AZP-05, AZP-09, AZP-12 |
| Independent installation | 8 | Clean-clone and wheel install across Linux/macOS/Windows; offline JSON path, optional OSS extras | AZP-14 |
| Documentation | 5 | English quickstart, examples, API/schema reference, honest limitations and safe public docs/demo | AZP-14 |
| CI/supply chain | 7 | Green required checks on exact SHA, pinned reviewed actions, dependency/secret scan, SBOM/provenance | AZP-00-H, AZP-13/14 |
| Release/versioning | 5 | SemVer, reproducible artifacts, checksums/signatures and independent verification | AZP-15 |
| License/governance | 4 | MIT authored code, third-party license inventory, CONTRIBUTING/SECURITY, full history/IP review | OSS-01/02 |
| Differentiation | 5 | Transparent benchmark vs relevant alternatives using same synthetic cases, false-positive/negative denominators and reproducible commands | AZP-06/12 |
| Community | 6 | Real independent installs, feedback, issue response and contributor onboarding; report actual numbers only | AZP-16 |

## Priority order and exit criteria

- Q0 (P0, immediate): stop treating stacked PRs as accepted. Resolve runner/account issue #3; independently obtain full clean-clone tests on final candidate and hosted green exact-SHA checks. Review and merge PR #4, #5, #6, #7 and subsequent PRs in order, retarget each child as needed, verify branch protection eligibility, no forced bypass.
- Q1 (P0, before any real I/O): complete AZP-04 independent scope review; keep AZP-05A fixture-only; AZP-05B requires separately reviewed actual transport and isolated tests, not just metadata checks. No unsafe feature enabled while CI is red.
- Q2 (P0, early public alpha): bring OSS-01–05 forward after Q0. Audit all reachable history/branches and rights, redact sensitive fixtures, verify clean installs and release docs. Obtain owner approval for Public visibility; verify anonymous clone. If private-plan protection is unavailable, document the limitation and recheck effective rules immediately after approved visibility change before accepting contributions. Alpha is not GA.
- Q3 (P0): finish core product, reproducible ground-truth tests and all G01–G14. Publish signed/checksummed release, SBOM, provenance and independent verification instructions. No unverified Production or compliance claims.
- Q4 (P1): report actual coverage and fuzz/mutation evidence, OpenSSF Scorecard output with tool version and exceptions, comparative benchmarks, external security review, accessibility and platform QA.
- Q5 (P2): publish English docs, maintain response policy, collect real community feedback, track adoption and fix issues. No target score awarded without evidence.

As of 2026-11-25 main remains at 45c0571; PRs #4–#7 unmerged; latest AZP-04 hosted run 45573574290 failed with all four jobs steps=null. No root cause confirmed, no Scorecard/coverage score measured, no release or public visibility verified. Record exact SHAs, tool versions, test commands, reviewer, outcomes and residual risk for each gate. The 12-dimension rubric is a project-specific assessment, not an industry certification.

Q0 update: see [Q0_ACCEPTANCE.md](Q0_ACCEPTANCE.md). PR #8 has also failed hosted CI; all four jobs steps=null and two log fetches returned BlobNotFound. A reproducible verified-snapshot acceptance harness is implemented and its seven focused synthetic tests passed. Full repository and hosted acceptance remain blocked.

Q0/Q1 follow-up: PR #9 head 4a7a3a4 also failed hosted checks with null steps; no root cause verified. Strict extras test counts and no-skip enforcement added; preliminary scope review closes local drift/clock/directory gaps. See Q1_SAFETY_REVIEW.md. Independent review, full clean-clone suite, CI, merges and protection still block acceptance. No public release or live HTTP.

Q2 preparation: see Q2_PUBLIC_ALPHA.md. History inventory and selected file screening recorded, local audit and core wheel SBOM tools tested with nine synthetic cases. Full content audit, independent review, built artifacts, extras SBOMs and actual public alpha remain blocked. Q0 remains first priority.

Q2-H follow-up: complete reconstructed runtime/test suite locally exercised, one erroneous test fixed. Full extras 113/113, core-only 109/109 plus four optional skips; reproducible core wheel and local fresh install verified. See Q2_H_ACCEPTANCE.md. Independent full checkout, actual final artifacts, hosted checks, protections and full history/rights audit remain blocking; no claimed rubric score.

Alpha gate checkpoint: see ALPHA_RELEASE_GATE.md. Full enumerated 177-blob file-content pattern screen complete for baseline only; 134 local tests pass in full extras, 130 core passes plus four expected skips. Exact candidate evidence and artifact source checks added; no release authorization or achieved quality score. Q0/Q1/Q2 still blocked pending independent and hosted evidence, full history/rights and distribution checks.

Offline checkpoint: 140 full-extras local tests pass, observed installed dependency/license evidence and privacy screening recorded. Core-only rerun interrupted. Actions work deferred; no merge or public visibility change. See OFFLINE_ACCEPTANCE.md.

Offline build checkpoint: 144 reconstructed full-extras tests pass; core 134 pass with ten optional skips. Exact-source staged candidate build and canonical sdist, actual updated Wheel input verification, synthetic two-build reproducibility and independent OS runbook recorded. Toolchain advisories open; final full clone, independent and hosted evidence, official SBOM and rights gates remain outstanding. See OFFLINE_BUILD_AND_QA.md.

AZP-06 checkpoint: local offline product engineering candidate, 157/157 full extras, 146 core passes with 11 optional skips; four hand-authored seeded faults detected, three beyond status-only checks. No new quality score, independent or hosted acceptance, public release or live execution. See SEMANTIC_FIXTURES.md.

AZP-07 offline checkpoint: 19 synthetic metadata scenarios, 14 new tests, full reconstructed extras 171/171, core 159 pass/12 optional skips. No live authentication, real issuer, cryptographic verification, independent or hosted acceptance. No quality score inferred. See AUTHN_CONTRACTS.md.

AZP-08 offline candidate: 17 focused engine/schema tests passed, 7/7 fixed cases and 4/4 seeded fault cases detected in a deterministic serial model. Three CLI integration tests added but not run. Full clone, final artifacts, independent/hosted acceptance and all release gates remain open. See MUTATION_FIXTURES.md.

AZP-09 offline candidate: 16 new plus 17 inherited mutation tests passed in local exact-blob reconstruction; three-engine fixed suite 36/36, eight synthetic fault cases and twenty distinct findings. No full project/main CLI or independent/hosted acceptance. See ORCHESTRATION.md. No quality score or release authorization.

AZP-10 offline reporting candidate: 51 focused/inherited local tests passed, five output formats and gate-consistent synthetic reporting. Formal SARIF schema, platform imports, primary CLI/full checkout, final artifacts and independent/hosted acceptance remain pending. See REPORTING.md. No new quality score or release authorization.

AZP-11 offline candidate: 63 focused/inherited local tests pass; actual loopback HTTP and static Chromium desktop/mobile markup checked. Chromium navigation blocked by administrator policy, full browser E2E and independent accessibility/security remain open, as do full checkout and final artifacts. See DASHBOARD.md. No release authorization.

AZP-12: 12 focused local tests pass and actual instrumented 36/1,026-case workload reports recorded. No independent performance guarantees, final package, hosted CI, full suite or release authorization. See PERFORMANCE.md.

AZP-13: 23 focused tests pass; trusted lock/closure/RECORD and bundle bytes checked with synthetic fixtures. Updated build-tool floors and installed preflight; actual old environment blocked. No comprehensive advisory clearance, real vetted locks, final builds, signed provenance, full suite or hosted acceptance. See SUPPLY_CHAIN.md.

AZP-14 focused local run 106/106 (eight new) with source launcher and portability documentation. Actual full clone, Windows/macOS, Python 3.11, reviewed locks and final artifacts unverified. No quality score or release approval. See PORTABILITY.md.

AZP-15 evidence: complete remote baseline tree manifest identity, local snapshot incomplete (22/145), 117 focused extras pass and 91 core passes/26 optional skips. Current file text screen with four pattern groups returns zero matches, not comprehensive audit. Installed toolchain preflight blocked; all final acceptance blockers remain recorded in FINAL_ACCEPTANCE.md. No measured quality score or release approval.
