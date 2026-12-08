# AuthZProof — 100% Open-Source Engineering Roadmap

**Baseline: 2026-11-23** · **License: MIT** · **Repository: Private (verified 2026-11-25); public distribution planned** · **Target: verifiable, free/self-hosted v1.0.0**

**Scope:** authorized testing and repeatable evidence for API authentication/authorization contracts, especially OWASP API1 BOLA, API5 BFLA, multi-tenant separation, scopes, role enforcement, mass assignment, replay and access-control regressions. The first working vertical slice is strictly offline. **No milestone beyond AZP-01 is accepted by merely having this roadmap.**

## 1. Product principles

1. **Explicit written authorization required** for active tests. No guessed public targets, credential stuffing, broad network exploration, brute force, hidden endpoints, destructive requests or default outbound traffic. Only declared lab hosts are in-scope.
2. **Offline-first and data-minimizing:** JSON policy + OpenAPI 3.1 + synthetic fixtures; no storage of raw tokens, full responses or customer records in reports by default.
3. **Evidence not exaggeration:** HTTP status-only equality is a regression signal, **not** BOLA/BFLA security proof. Later probes require resource-ownership checks, semantic response assertions and negative controls.
4. **Completely open-source core:** CLI, API test runner, optional local UI, fixtures, docs, CI, release scripts and OCI build sources available under reviewable licenses. No mandatory paid service, SaaS, account, telemetry or cloud.
5. **Safe system behavior:** allowlist, rate limits, concurrency caps, idempotent test fixtures, dry-run, kill switch, scoped tokens, audit, retention/redaction and explicit mutation consent.
6. **Deterministic release checks:** every implemented feature has reproducible positive and negative tests, versioned schema and failure evidence; CI badges report only actually executed tests.
7. **Open interfaces:** OpenAPI, SARIF, JSON, JUnit; do not tie output to proprietary vendor APIs. Any optional integrations are adapters.

## 2. Work packages / acceptance matrix

**State legend:** ✅ implemented offline foundation, ◻ pending; exact source tests and CI run link required before marking additional phases complete.

| Phase | Status | Priority | Implementation | Evidence required |
| --- | --- | --- | --- | --- |
| AZP-00 | ✅ foundation | P0 | Repo MIT license, clean structure, README, security/community files, changelog, CI bootstrap, synthetic demo, release gates | Reproducible local tests; root metadata and license visible; no actual v1 release claimed |
| AZP-01 | ✅ foundation | P0 | Python stdlib CLI `doctor/plan/verify`, OpenAPI 3.1 **JSON** operation IDs, bounded policy input, offline status-only comparisons, JSON/SARIF, passing/failing fixtures | `unittest` + CLI exit 0/1/2, rejection of tokens/bodies in observations, zero network paths |
| AZP-02 | ◻ pending | P0 | Policy schema v1 and OpenAPI/YAML support, server URL provenance, stable test IDs, schema migrations, contract tests, typed error diagnostics | Schema validation and compatibility goldens, malformed YAML/JSON fuzz and size-limit tests |
| AZP-03 | ◻ pending | P0 | Test case matrix generator from security schemes, operations, role/tenant labels, expected deny and allow controls, resource ownership assertions | Exact expected matrix snapshots, policy mutation tests, no invented permissions |
| AZP-04 | ◻ pending | P0 | **Authorization and scope gate:** allowlisted user-owned lab only, explicit opt-in, manifest of permitted routes/verbs, TTL, budgets, dry-run, safety switch | Out-of-scope hosts/methods/redirects/DNS rebinding rejected; offline/network-disabled default proven |
| AZP-05 | ◻ pending | P0 | Opt-in local HTTP executor with strict target validation; TLS verification, redaction, timeouts, rate/concurrency caps, retries only for safe requests | Isolated mock server tests; denial of public/unknown hosts, redirect escapes, SSRF and proxy bypasses |
| AZP-06 | ◻ pending | P0 | Role matrix and object ownership BOLA/BFLA runner; authorized positive/negative controls; response semantic assertions and prohibited-field fingerprints | Deterministic seeded vulnerable/fixed API fixtures: failures found only when expected and no tenant leaks |
| AZP-07 | ◻ pending | P0 | OAuth2/OIDC test persona adapter and token-memory vault; JWT claims checks, scopes, tenant roles, expiry/revocation and negative controls | Synthetic Keycloak realm; secrets never enter logs/reports; wrong issuer/audience tests |
| AZP-08 | ◻ pending | P0 | Mass assignment, property-level authorization, session/replay and idempotency tests in isolated synthetic sandbox; destructive mutations opt-in | Canary fixture rollback, concurrency/race verification, strict mutation budget and refusal in non-lab targets |
| AZP-09 | ◻ pending | P0 | Test suite orchestration: reproducible jobs, per-case evidence, deterministic offline replay, baseline diffs, deduplication and coverage accounting | Re-run equivalence, case-level traceability, privacy redaction, accurate missing/unknown counts |
| AZP-10 | ◻ pending | P1 | SARIF/JUnit/JSON/HTML reports, OWASP ASVS/API Top 10 mappings, validated severity, actionable remediation evidence | SARIF schema validator, offline HTML report with XSS tests, no sensitive bodies in outputs |
| AZP-11 | ◻ pending | P1 | Local optional browser UI (React/TypeScript or lightweight OSS equivalent) for plans, results and evidence; no hosted backend required | Accessible keyboard flows and headless E2E, CSP and zero cloud telemetry |
| AZP-12 | ◻ pending | P1 | OSS-only observability (OpenTelemetry opt-in), benchmark harness, bounded memory/CPU, cancellation, run metadata and fault tolerance | Reproducible p95/runtime/error benchmarks; run termination and interruption recovery |
| AZP-13 | ◻ pending | P0 | Security and supply chain: secret/SAST/DAST on local lab, dependency licenses, SBOM, reproducible Python wheel/sdist, pinned CI, provenance/signatures | No untriaged exploitable high/critical vulnerabilities, verification by independent reviewer |
| AZP-14 | ◻ pending | P0 | Portable CI scripts, contributor guide, threat model, triaged Issues, changelog, documentation of exactly supported modes | Public clean-clone install on Linux/macOS/Windows + CI pass on release SHA |
| AZP-15 | ◻ pending | P0 | v1.0.0 Release Candidate and public GA: verified artifacts, evidence, docs, signatures/checksums, coverage and release notes | Every required [release gate](docs/RELEASE_GATE.md) PASS, independent authorized lab reproduction |
| AZP-16 | ◻ pending | P1 | Maintenance/security response, version support, backwards-compatible policy migration, community contribution and adoption | First patch release, documented response routing and public support cadence |

## Foundation acceptance checkpoint

AZP-00-H is an additional hardening checkpoint (not a replacement for the 17 original phases). See [hardening status](docs/FOUNDATION_HARDENING.md) and [task-level implementation backlog](docs/IMPLEMENTATION_BACKLOG.md). The repository remains private, CI is blocked, and no foundation phase is fully release-accepted. Complete H-05–H-07 before accepting AZP-02; do not bypass required checks or change visibility automatically.

## 3. Dependencies and delivery milestones

**Critical path:** AZP-00/01 → AZP-02/03 → AZP-04/05 → AZP-06/07/08 → AZP-09/10 → AZP-13/14 → AZP-15. AZP-11/12 can run in parallel after safe I/O exists; all v1 must-have safety gates block GA.

| Milestone | Required outcome | Target version |
| --- | --- | --- |
| M0 Offline foundation | Strict offline status regression and synthetic demo only | 0.1.0-dev |
| M1 Policy & authorized executor | Validated schema, safe opt-in lab target, portable runner | 0.2.0-alpha |
| M2 Security flows | BOLA/BFLA, persona, cross-tenant and property controls with negative fixtures | 0.5.0-beta |
| M3 Evidence/UX | SARIF/JUnit/HTML, local UI, coverage and benchmarks | 0.8.0-rc |
| M4 Public GA | Zero mandatory paid dependencies, reproducible install, all release gates | 1.0.0 |

## 4. Threat and quality gates by feature

- **Authorization runner:** reject targets outside **operator-signed/explicitly approved** private lab host list; restrict DNS/IP/redirect destinations; default dry-run, bound requests, methods, concurrency and token lifetime; no brute force.
- **Tenant isolation:** enforce both application-level resource authorization and observation assertions; when a 404 matches, do not claim absence of body/metadata leaks without checking those artifacts.
- **Credentials:** use short-lived test-only personas stored in memory or OS credential store, never in repository, query string, CLI argv, JSON reports, screenshots or CI logs.
- **Report generation:** escape HTML, scrub secrets/PII and prevent CSV formula injection; output no exploitable target enumeration.
- **Releases:** every public statement maps to a passing test and explicit test environment; expose known limitations and confidence bounds.

## Public distribution commitment

The intended destination is a genuinely public MIT-licensed GitHub repository with anonymous clone, documented free local installation, source and test availability, reproducible releases and no mandatory paid services. Follow [public release plan](docs/PUBLIC_RELEASE_PLAN.md) (OSS-01–OSS-08). A sanitized public alpha may precede stable GA only after privacy/IP/history/license audit, verified core tests and explicit visibility approval; all G01–G14 still block v1.0.0.

## AZP-02 implementation candidate

Policy/observation v1 JSON Schemas, deterministic IDs/order, version validation and canonical v1 migration, local OpenAPI 3.0/3.1 JSON and optional restricted YAML, bounded local reference inspection and server provenance are implemented in a stacked candidate branch. See [contracts](docs/CONTRACTS.md). Targeted module checks passed (see contracts evidence); acceptance is pending full-suite exact-SHA tests and AZP-00-H infrastructure; no live runner or full OpenAPI validation is claimed.

## AZP-03 implementation candidate

A bounded, offline v1 authorization expectation matrix with explicit RBAC/ABAC/direct ReBAC predicates, actor/resource/scope/tenant/ownership bindings, positive/negative planned controls, unknown/conflict reporting, stable IDs, expectation digest and guarded policy export is implemented on a stacked candidate branch. See [matrix contract](docs/MATRIX.md). No automatic permission inference, network execution or verified security coverage. Eleven targeted local harness checks passed with matrix and fixture Git blob hashes verified (see MATRIX.md); acceptance remains pending full-suite and hosted checks.

## AZP-04 implementation candidate

Offline safety preflight with versioned manifest, explicit digest confirmation, loopback-only origin validation, exact read-only route/case allowlist, expiry/revocation, bounded simulated budgets, stop-file checks and sanitized audit output. See [scope gate](docs/SCOPE_GATE.md). Fifteen targeted local tests passed; exact-SHA full CI and prior gates remain pending. The pass never authorizes actual execution; real transport/peer validation, runtime request budgets and in-flight cancellation require AZP-05 integration and independent acceptance.

## AZP-05A fixture transport candidate

Offline deterministic outcome simulation with independent fixture inputs, bounded virtual budgets, fault and cancellation states, and status-only reports. Eleven focused local tests pass; no HTTP client or live permission added. See [fixture transport](docs/FIXTURE_TRANSPORT.md). AZP-05B remains blocked.

## High-quality public OSS target

See [weighted quality roadmap](docs/QUALITY_ROADMAP.md) for 12 evidence dimensions (100 points), aspirational 93/100 and Scorecard 9/10, measured sensitive-logic branch coverage target >=85%, independent audit, reproducible releases and real community adoption. Prioritize Q0 clean-clone/CI acceptance and early audited alpha rather than adding unaccepted phases indefinitely.

## Q0 acceptance implementation candidate

See [Q0 evidence and acceptance runbook](docs/Q0_ACCEPTANCE.md). Exact committed-tree archive verification, fail-closed local report and unified CI entry point implemented; seven focused synthetic harness tests passed. Full private repository test run, runner diagnosis, stack merge, dependency updates and protection remain blocked. Do not advance to live execution or claim full acceptance.

## Q0 follow-up and preliminary Q1 review

Q0 hosted run 45574932324 failed with null steps. Full-extras check now rejects skipped tests and reports actual test counts. Preliminary maintainer review hardens scope reloading, clock rollback and stop-directory identity. See [Q1 review](docs/Q1_SAFETY_REVIEW.md). Twenty-six focused tests passed, not the full suite. Independent review, Q0 acceptance and public alpha gates are still outstanding; live execution remains disabled.

## Q2 public alpha preparation candidate

See [Q2 audit](docs/Q2_PUBLIC_ALPHA.md), [dependency inventory](docs/DEPENDENCY_INVENTORY.md) and [quickstart](docs/QUICKSTART.md). Branch-reachable history inventory and selected pattern screening are complete for the recorded baseline only. Redacted local history audit, core-wheel RECORD/SBOM checker, packaging metadata and English setup instructions added; nine focused synthetic tests passed. Full history, IP/privacy/license, actual built artifacts, independent installs and Q0/Q1 acceptance remain NO-GO. No visibility change.

## Q2-H acceptance evidence

See [Q2-H checkpoint](docs/Q2_H_ACCEPTANCE.md). Exact reconstructed code and test inputs enabled the complete local suite: one erroneous matrix test fixed; 113 full-extras passes, 109 core passes plus four optional skips; both smoke suites exit zero. Baseline wheel built twice byte-identically, RECORD and exact source content checked, core SBOM and fresh Linux offline install verified. This does not establish full-clone or final-SHA hosted acceptance; full history/IP/privacy/license, complete sdist and independent QA remain outstanding. Public visibility and live execution still NO-GO.

## 5. Next implementation batch

**Q0 acceptance next; AZP-05B blocked for live execution:** first accept AZP-00-H/AZP-02/AZP-03/AZP-04 with full tests and hosted CI; then build an independently reviewed lab-only transport with real enforcement, preserving actor/resource/case bindings. Treat unknown/conflicting expectations and offline preflight output as non-executable. Assign one PR per phase with strict definition-of-done, tests and reproducible proof. Do not create a v1 GitHub Release based only on documentation or initial offline CI.

## Public alpha gate implementation

See [alpha release gate](docs/ALPHA_RELEASE_GATE.md). Fifteen exact-SHA evidence slots, distribution/source identity checks, 21 new tests and branch-reachable file-blob pattern screening of 177 unique hashes implemented. Full local reconstructed check: 134/134 extras, 130 core passes and four expected skips. Prior Wheel source comparison passed. Gate remains NO-GO: full remote/history/rights review, complete final sdist, independent cross-platform checks, green hosted CI and protected merged main are outstanding. No new live execution or public release.

## Offline acceptance checkpoint

See [offline acceptance](docs/OFFLINE_ACCEPTANCE.md): local resolved dependency and license evidence, six new tests, full-extras 140/140 on reconstructed files, remote text pattern screening, and commit metadata privacy review item. Actions deferred; final artifacts, independent checks, rights and CI still open.

## Offline build and QA checkpoint

See [offline candidate build and QA](docs/OFFLINE_BUILD_AND_QA.md). Exact-tree candidate builder, canonical sdist and repeated artifact verification implemented; 144 local full-extras tests pass, core 134 passes with ten expected skips. Synthetic full build has reproducible wheel and normalized sdist; actual baseline package inputs and fresh Linux wheel install checked. Three known toolchain advisory findings remain open; full remote final artifacts, official SBOM validation, independent platform/rights reviews and deferred Actions remain NO-GO.

## AZP-06 offline semantic candidate

[Semantic fixtures](docs/SEMANTIC_FIXTURES.md): synthetic BOLA/BFLA/TENANT allow/deny controls, in-memory ownership/role/tenant lab, resource-set and effect-count checks, versioned schema and CLI, deterministic ground-truth accounting. 13 new tests, full reconstructed 157/157 extras and 146 core passes with 11 optional skips. Custom six-case fixture passes. Live transport AZP-05B, independent review, exact final artifacts and hosted acceptance remain blocked; Actions deferred. Next offline candidate: AZP-07 synthetic OAuth2/OIDC contract and lifecycle verification without actual issuer credentials or network execution.

## AZP-07 offline authentication candidate

[Authentication contracts](docs/AUTHN_CONTRACTS.md): synthetic personas, access/ID purpose separation, issuer/audience/subject/scope/nonce checks, virtual time and revocation/replacement fixture simulation, claim-value omission, versioned schema and CLI. Built-in 19/19 cases and 14 new test methods pass; full reconstructed extras 171/171, core 159 pass/12 optional skips. Real JWT/issuer, independent review, final artifacts and hosted acceptance remain outstanding. Next offline phase AZP-08: property-level and replay/idempotency simulation, without external state mutation.

## AZP-08 offline mutation candidate

[Mutation fixtures](docs/MUTATION_FIXTURES.md): bounded synthetic state and read/write policies, explicit synthetic mutation consent, full-state and effect assertions, atomic rejection, actor-scoped idempotency, stale-revision schedules and fixed/fault-seeded corpus. 17 focused tests pass, 7 cases/19 steps in the fixed lab and 4/4 seeded fault cases detected. CLI/schema/packaging integration and three CLI tests added, full integration not yet executed. Live transport, independent/hosted acceptance and public release remain gated. Next offline candidate: AZP-09 orchestration and sanitized evidence aggregation.

## AZP-09 offline orchestration candidate

[Orchestration](docs/ORCHESTRATION.md): three allowlisted synthetic domain adapters, versioned manifest/SDK, deterministic input/case/finding IDs, redacted aggregation, coverage gates, integrity validation and baseline comparison. 16 new plus 17 inherited mutation tests pass locally; fixed 36/36, faulty eight failed cases and 20 deduplicated findings. Primary CLI/full-suite, earlier status/transport/matrix/scope integration, independent acceptance and release gates pending. Next offline phase AZP-10 reporting.

## AZP-10 offline reporting candidate

[Advanced reporting](docs/REPORTING.md): five formats, executive totals and gate-aware baseline summaries, contextual OWASP mapping, unassessed vulnerability severity, deterministic fingerprints, checked evidence, escaped offline HTML and versioned JSON Schema. 18 new + 33 inherited tests pass locally. Primary CLI/full checkout, SARIF official schema and external consumer imports, independent browser/hosted acceptance and release gates remain pending. Next offline candidate: AZP-11 local dashboard.

## AZP-11 local dashboard candidate

[Dashboard](docs/DASHBOARD.md): read-only verified snapshot, executive overview, expandable coverage, findings search/filter/sort, baseline and evidence inspection, four report exports, system/light/dark and responsive accessible markup, loopback capability and request/security headers. 12 new + 51 inherited tests pass. Static Chromium rendering checked; browser loopback navigation blocked by environment policy. Full checkout/primary CLI, independent browser/accessibility/security and hosted acceptance pending. Next offline candidate: AZP-12 performance and observability.

## AZP-12 performance candidate

[Performance](docs/PERFORMANCE.md): 36/1,026-case workloads, child deadline, P50/P95/P99 wall/CPU/heap measurements, budgets, deterministic workload/source identity, integrity checks, baseline comparison, local HTML and event logs. 12 focused tests passed; measured 10 standard and five large samples recorded. Full suite, actual OS cancellation, independent measurements and final artifacts remain pending. Next offline candidate AZP-13 supply chain and release hardening.

## AZP-13 offline supply-chain candidate

[Supply-chain security](docs/SUPPLY_CHAIN.md): trusted lock/directory verification, target wheel compatibility and closure, strict RECORD hashes, release bundle digests, refreshed advisory floors and installed build preflight. 23 focused tests pass; installed old toolchain rejected. Real reviewed wheelhouse, exact final artifacts, full advisory/SBOM/provenance and independent acceptance remain blocked. Actions pinning deferred. Next AZP-14 portability/documentation and acceptance.

## AZP-14 portability checkpoint

[Portability](docs/PORTABILITY.md): dependency-free developer launcher, UTF-8 and argv/cwd handling, source/verified-install/uninstall runbook, CLI and SDK references, troubleshooting and ADR. 106 focused reconstructed Linux tests pass (8 new). Actual Windows/macOS and Python 3.11 runs, platform-specific trusted locks, full checkout/primary CLI, final artifacts and release gates remain pending. Next AZP-15 is acceptance and release preparation, not automatic publication; Actions deferred.

## AZP-15 acceptance checkpoint — NO-GO

[Final acceptance](docs/FINAL_ACCEPTANCE.md): add exact Git tree manifest and local snapshot byte verifier, 11 new tests; 117 focused extras pass, core 91 pass/26 optional skips. Baseline 145-file tree identity matches; 22 files locally match and 123 missing. Current file text screen of 145 files has no matches for four pattern groups. Old installed toolchain preflight blocked. Full clone, primary CLI, final artifacts, current full audit, independent platform and security evidence, protected merge and deferred CI remain P0. No alpha/GA release; AZP-16 follows only after actual release acceptance.

## AZP-15A full source reconstruction and integrated regression

[Integrated regression](docs/INTEGRATED_REGRESSION.md) records the complete verified AZP-15 source tree, Linux core and extras regression, primary CLI integration, and local wheel/sdist checks. Hosted runner recovery, clean-history and cross-platform verification, and release approvals remain open.

## AZP-FINAL-01C — Protection gate and OSS readiness

[Current acceptance and release blockers](docs/FINAL_01C_RELEASE_READINESS.md). Previous integration Linux CI recovered (297 full-extras tests, 259 core passes and 38 skips per Python version). Add macOS/Windows hosted CI and portable acceptance environment handling. New SHA checks, effective main protection, independent audits and artifact acceptance remain pending. No packaged release until these gates close; AZP-16 remains post-release maintenance.

## AZP-FINAL-02 — Integrated main acceptance

[Integrated acceptance](docs/FINAL_02_INTEGRATED_ACCEPTANCE.md) adds a strict full-history gate and exact merged-tree verification. Prior stack ancestry confirmed; effective branch protection, new CI and protected main acceptance remain pending. FINAL-03 audit may proceed on the candidate without bypassing the merge gate.

## AZP-FINAL-03 — Security, privacy, license and supply-chain audit

[Security audit](docs/FINAL_03_SECURITY_AUDIT.md): redacted history scanning, strict tracked-file checks and advisory inventory evidence gate. Current advisory, legal/IP, full independent source/security and release acceptance remain pending. FINAL-04 is artifact engineering; do not publish before all mandatory gates.

## AZP-FINAL-04 — Release engineering

[Candidate engineering](docs/FINAL_04_RELEASE_ENGINEERING.md) adds a complete local candidate bundle and clean install acceptance workflow, plus targeted Windows/macOS fixes. Independent artifact validation, signatures, protected main and alpha approval remain required before FINAL-05.

## AZP-FINAL-05 — Alpha publication preparation

[Publication runbook](docs/FINAL_05_PUBLICATION.md) defines exact merged-main and trusted evidence/bundle preflight, owner-approved manual publication and independent post-publication verification. Candidate version 0.1.0a1; target Git tag v0.1.0-alpha.1. NO-GO until effective protection, independent review and signed exact-main artifacts are accepted.
