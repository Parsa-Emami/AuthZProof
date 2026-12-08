# Changelog

## [Unreleased]

### Added
- Initial **offline-only v0.1.0 development foundation** with OpenAPI 3.1 JSON operation registry, policy matrix validation, recorded HTTP-status verification, deterministic JSON/SARIF reports and negative fixtures.
- Stdlib unit/CLI tests and GitHub Actions verification matrix.
- Public OSS roadmap, security/privacy threat model, project architecture, community documentation and release Go/No-Go gates.

### AZP-02 candidate
- Bundled v1 policy/observation JSON Schemas, deterministic canonical migration and typed diagnostics.
- OpenAPI 3.0/3.1 JSON, restricted optional YAML, local pointer validation, server declaration provenance and CLI inspect/schema/migrate.
- Public distribution checklist for MIT source, anonymous clone, license/history review and reproducible release evidence. Acceptance pending.

### AZP-03 candidate
- Explicit bounded offline RBAC/ABAC/direct ReBAC matrix, scopes, tenant and ownership selectors, stable case IDs, conflicts and missing expectation/control reporting, v1 policy export and synthetic demo.
- Matrix JSON Schema, regression tests and CLI integration; no live requests or security proof. Acceptance pending.

### AZP-04 candidate
- Offline versioned scope manifest, explicit SHA-256 confirmation, exact loopback origin and GET/HEAD route/case allowlist, approval TTL, revocation flag, dry-run budgets, stop-file checks and sanitized audit report.
- Scope schema, unapproved template, CLI, targeted tests and documented transport enforcement prerequisites. No live HTTP or DNS; acceptance pending.

### AZP-05A candidate
- Offline deterministic fixture outcomes, virtual timeout and budget, cancellation and failure reports, strict validation, 11 targeted tests and CLI smoke checks. Live transport remains disabled.
- Evidence-led 100-point OSS quality roadmap, early audited public alpha checkpoint and explicit acceptance priorities.

### Q0 acceptance candidate
- Add verified Git snapshot acceptance tool, seven focused tests, unified hosted checks and explicit blocker/merge runbook. Full repository and hosted acceptance remain blocked.

### Q0/Q1 follow-up
- Add strict full-extras test count/skip reporting, manifest consistency reloads, clock reversal and stop-directory replacement checks; 26 focused tests passed. Independent review and full acceptance remain blocked.

### Q2 public alpha preparation
- Add redacted local history pattern audit, core wheel RECORD/SBOM verification, packaging metadata/source manifest, English quickstart and dependency inventory. Nine targeted synthetic tests pass; full audit and release remain NO-GO.

### Q2-H acceptance
- Correct matrix determinism regression test to change a named allow rule after reversing rule order; all 113 local full-extras tests and core-only checks pass.
- Record actual baseline wheel reproducibility, core SBOM, offline install and partial history screening evidence. Full clone, complete sdist and public release remain blocked.

### Changed
- AZP-00-H: bounded strict JSON parsing, duplicate-key/non-finite constant rejection, exact policy and observation fields, controlled input errors and negative tests.
- Portable local check command, task-level roadmap and PR evidence template; hosted CI and branch protection remain blocked.
- Corrected repository visibility claims; no public release or network capability added.

### Limitations
- No live API testing, full OpenAPI validation, authentication adapter, request-body inspection, leakage detection, active BOLA/BFLA proof, token verification or self-hosted dashboard. These are planned milestones, **not implemented**. A matching status is only a regression signal.

### Public alpha gate
- Add fifteen-slot private exact-SHA evidence validator and distribution/source identity checks, with 21 new tests. Local reconstructed suite: 134 full-extras passes, 130 core passes and four optional skips.
- Screen 177 enumerated branch-reachable file blobs against six common secret patterns; zero matches, not a comprehensive history/privacy/IP audit. Keep public release NO-GO pending full gates.

### Offline acceptance
- Add offline resolved dependency and license-file evidence with optional packaging test tool, six new tests, and recorded environment inventory. Full reconstructed extras suite 140/140 passed; core-only rerun interrupted.
- Screen accessible issue/PR/comment text and classify commit email metadata without exposing addresses. Independent privacy/IP review and final acceptance remain pending; Actions deferred.

### Offline build and QA
- Add trusted exact-tree candidate builder, allowlisted staging, canonical source archive metadata, repeated build hash comparisons and four tests. Both reconstructed check commands pass (144 full extras, 134 core passes and ten optional skips).
- Record actual local wheel install and synthetic reproducible sdist integration, targeted pip/setuptools advisory findings and independent platform runbook. Final remote artifacts, comprehensive advisory/official SBOM validation and independent acceptance remain open.

### AZP-06 synthetic semantic fixtures
- Add bounded versioned synthetic fixture evaluation, fixed and fault-seeded in-memory ownership/role/tenant lab, resource and effect-count checks, reason codes, control coverage and case-level ground-truth accounting.
- Add semantic CLI/schema and example, packaging completeness checks and 13 tests. Local full extras 157/157; core 146 passed with 11 optional skips. No live execution, independent acceptance or public release.

### AZP-07 synthetic authentication contracts
- Add bounded synthetic claim metadata evaluator, access/ID token-purpose checks, virtual lifetime/revocation/replacement scenarios, deterministic control coverage, redacted claim values, CLI and v1 schema.
- Add 19 built-in cases, four-case example and 14 tests; local reconstructed full extras 171/171, core 159 pass/12 optional skips. No real token verification or issuer, network execution or independent acceptance.

### AZP-08 synthetic property and replay fixtures
- Add bounded offline read/write model, explicit synthetic consent, full post-state assertions, atomic rejected writes, actor-scoped idempotency and stale revision checks.
- Add schema, CLI, custom fixture and packaging checks; 17 focused tests passed, three CLI tests added but not executed locally. Seven built-in cases, nineteen steps, four seeded fault cases detected. No actual mutation or concurrent API test.

### AZP-09 synthetic orchestration and evidence
- Add allowlisted three-engine SDK/manifest orchestration, deterministic input identity, case/reason aggregation, evidence integrity checks and baseline diff with changed-input/removal gating.
- Add schema, standalone CLI, primary CLI wiring, example and packaging smoke checks; 16 new and 17 inherited mutation tests passed locally. Main CLI/full project check pending. No signed evidence, live execution or public release.

### AZP-10 synthetic reporting
- Render verified evidence to JSON, locationless SARIF, JUnit XML, self-contained HTML and evidence JSON. Gate-aware summaries, contextual OWASP tags, unassessed vulnerability severity, hashed job labels and scope-aware baseline reporting.
- Add versioned report schema, standalone CLI tests, primary CLI wiring, smoke/packaging checks and CI interoperability guidance. 51 focused/inherited local tests passed; complete checkout and external consumer validation pending. No hosted workflow change or public release.

### AZP-11 local dashboard
- Add stdlib loopback-only read-only dashboard with private per-launch capability, validated evidence snapshot, overview, coverage, findings filters, baseline and evidence views, four report exports, responsive system/light/dark interface and security headers.
- 63 focused/inherited tests pass; local HTTP checked, static Chromium layout/keyboard/details checked; browser-to-server blocked by administrator policy. Primary CLI and wheel membership wired, full checkout acceptance pending.

### AZP-12 performance and observability
- Add isolated synthetic benchmark samples, deadline and measured resource gates, percentile metrics, checked evidence, baseline comparison, local HTML and structured sample logs.
- Record actual standard and large workload results and 12 focused passing tests. Main CLI/full checkout, OS signal and independent hardware/platform acceptance pending.

### AZP-13 supply-chain integrity
- Add trusted offline wheelhouse lock/closure and RECORD verification plus manifest-bound release bundle byte verification, 23 focused tests.
- Raise setuptools floor to 84.1.0 and require installed setuptools>=84.1.0/pip>=26.2.0 before candidate build. Actual old toolchain blocked; patched build not executed. Record mutable Actions tags/unhashed install as deferred controls.

### AZP-14 portability and developer experience
- Add portable source-mode developer launcher and eight tests; 106 focused/inherited reconstructed Linux tests pass.
- Consolidate README, installation/uninstallation, platform matrix, CLI/SDK references, troubleshooting, contributor guidance and portability ADR; replace outdated installation guidance with reviewed offline wheelhouse procedure. Full checkout and independent platform acceptance remain pending.

### AZP-15 release acceptance checkpoint
- Add offline Git tree manifest and local snapshot verifier, with 11 focused tests and independent git write-tree comparison. 117 reconstructed extras tests passed; core-only 91 passed with 26 optional skips.
- Record actual 145-file baseline tree identity, incomplete 22-file local reconstruction, current-source text screen and explicit NO-GO completion runbook. Old toolchain blocked; no final artifacts, full checkout, independent acceptance, CI changes, merge or publication.

### AZP-15A integrated regression

- Reconstruct and verify the entire 150-file AZP-15 baseline tree, then run the complete Linux core and extras suites and build local wheel/sdist candidates.
- Require at least one genuine test success and check every declared test extra before the strict regression run.
- Exercise the matrix-to-policy round trip, dashboard/report export parity, and the benchmark workflow through the primary CLI. See [integrated regression](docs/INTEGRATED_REGRESSION.md).

### AZP-FINAL-01C candidate
- Add hosted Windows/macOS exact-snapshot checks for Python 3.11/3.13 core and extras with isolated virtual environments and pinned actions.
- Normalize inherited Python environment keys case-insensitively and force UTF-8 for snapshot checks; regression tests cover environment isolation and non-ASCII Git paths.
- Reconcile public repository visibility and historical Linux CI evidence in current release documentation. New candidate results and publication remain pending.

### AZP-FINAL-02 candidate
- Add read-only integration ancestry/tree validator, exact base and merge identity checks, nine regression tests and required-check candidate workflow.
- Record prior PR ancestry and actual 299-test Linux baseline; retain all merge/release blockers.

### AZP-FINAL-03 candidate
- Harden tracked sensitive-path guard and history scanner, add count-only CI and metadata privacy counts; reject replace refs and unsupported ref roots.
- Add exact dependency advisory coverage comparator and regression tests; align build inventory with existing pip and packaging requirements.
- Record actual FINAL-02 CI and resolved test dependency observations. New CI and independent release acceptance remain pending.

### AZP-FINAL-04 candidate
- Add candidate bundle generation, metadata verification, core SBOM, manifest/checksums, isolated installed CLI and uninstall checks, unsigned build evidence and read-only CI.
- Target Windows archive EOL drift and macOS dashboard startup timeout without relaxing test policy.
- Retain development version 0.1.0 until approved alpha versioning; no release or tag.

## 0.1.0a1 — unpublished alpha candidate

- Align Python package, CLI version and SARIF tool version with the alpha candidate; retain contract schema versions.
- Add fail-closed final publication preflight, exact merged-main/artifact/evidence binding, release notes draft, maintenance policy and version regression tests.
- Prior FINAL-04 hosted Linux, Windows and macOS acceptance and reproducible candidate build passed; this new SHA needs fresh checks. No publication, tag or signature implied.
