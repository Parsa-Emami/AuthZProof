# Executable implementation backlog

This supplements ROADMAP.md, not a claim of completed work. AZP-02.01–03 are implementation candidates with selected module-level tests passing (see CONTRACTS.md); full acceptance remains pending. AZP-03.01–02 are implementation candidates with 11 targeted local harness checks passed (see MATRIX.md), pending full acceptance. AZP-04.01–02 have an offline preflight implementation candidate with 15 targeted local tests passing; real transport enforcement and full acceptance are outstanding (see SCOPE_GATE.md). AZP-05A offline fixture simulation candidate has 11 focused tests passing; full integration and AZP-05B live transport are pending. Q0 acceptance and OSS quality tasks are tracked in QUALITY_ROADMAP.md. Other tasks are pending except the implemented portions of AZP-00-H. Public release work is tracked separately in PUBLIC_RELEASE_PLAN.md. Each ID is a reviewable work item; use one phase PR, trace tasks to tests, and record exact SHA/CI evidence. All mandatory acceptance criteria in ROADMAP.md and RELEASE_GATE.md still apply.

| Phase / task | Deliverable | Acceptance evidence |
| --- | --- | --- |
| AZP-02.01 | JSON Schema for policy/observations, version migration | Unknown fields/versions rejected; backwards-compatible v1 fixtures |
| AZP-02.02 | OpenAPI 3.0/3.1 JSON and safe YAML loader, bounded references | Contract goldens; malformed, duplicate, recursive and oversize input tests; no remote ref fetch |
| AZP-02.03 | Stable operation/case IDs, typed diagnostics and schema docs | Deterministic IDs across ordering; CLI 0/1/2 regression |
| AZP-03.01 | Explicit role/tenant/ownership/scopes and RBAC/ABAC/ReBAC representations | Matrix goldens; undeclared permissions unknown, never inferred |
| AZP-03.02 | Positive/negative controls and coverage gaps | Deterministic matrix, missing/unknown counts, mutation of expected policies detected |
| AZP-04.01 | Operator-approved scope manifest, expiry, method/route budgets | Dry-run default, invalid/expired scope refused |
| AZP-04.02 | Destination policy, redirect/DNS validation and cancellation | Isolated lab tests deny every out-of-scope destination; no traffic by default |
| AZP-05A | Offline fixture outcomes, virtual budget and failure states | 11 local focused unit tests; full CLI/hosted acceptance pending |
| AZP-05.01 | Bounded authorized lab-only executor and transport adapter | TLS verification, timeout/cancel, safe retry/rate limits with synthetic server |
| AZP-05.02 | In-memory redaction and fault behavior | No sensitive log/report values; scoped negative network tests |
| AZP-06.01 | Seeded vulnerable/fixed lab, role and ownership checks | Both controls reproducible; resource semantics, not status alone |
| AZP-06.02 | Tenant isolation and false-positive/negative accounting | Ground truth corpus with documented denominators; no real customer data |
| AZP-07.01 | Synthetic OAuth2/OIDC personas and token lifecycle | Local test issuer, wrong audience/issuer, expiry and revocation tests |
| AZP-07.02 | Memory-only secret handling and scoped adapter | Secret canaries absent from artifacts/logs; no raw tokens in argv |
| AZP-08.01 | Property-level assertions and mutation consent/rollback | Local fixture reset, permitted field controls, no external state mutation |
| AZP-08.02 | Replay/idempotency and concurrency controls | Deterministic local one-effect checks, bounded test budget |
| AZP-09.01 | Run orchestration, stable IDs, sanitized evidence and baseline diff | Re-run equivalence; missing/unknown cases tracked |
| AZP-09.02 | Versioned adapters and public Python SDK contract | Compatibility tests, clear interfaces, no vendor lock-in |
| AZP-10.01 | Validated JSON/SARIF/JUnit and HTML reports | Schema goldens, escaping/XSS tests, truthful severity |
| AZP-10.02 | CI adapters and OWASP mapping | GitHub/GitLab/Jenkins local fixtures; no certification claim |
| AZP-11.01 | Optional offline/local UI | Keyboard, accessibility and CSP tests; no mandatory account |
| AZP-11.02 | Plan/results navigation and redacted export | Headless E2E, no cloud telemetry |
| AZP-12.01 | Opt-in metrics, benchmark harness | Reproducible p95, memory, CPU and error metrics with workload recorded |
| AZP-12.02 | Cancellation/recovery and comparison | Fault injection; benchmark methodology and limitations |
| AZP-13.01 | Threat-model review, SAST/dependency/secret/license scans | Triaged findings; no untriaged exploitable high/critical issues |
| AZP-13.02 | Fuzz/property/mutation testing and independent review | Reproducible seeds, coverage baseline, negative controls |
| AZP-13.03 | Reproducible wheel/sdist/OCI, SBOM and provenance | Independent verification of checksums/signatures and dependencies |
| AZP-14.01 | Windows/macOS/Linux clean-clone CI and protections | Green exact SHA and effective required checks |
| AZP-14.02 | Contributor, SDK/API, quickstart and public docs site | Clean-clone reproduction, documented supported versions |
| AZP-15.01 | RC, PyPI/OCI/GitHub distribution preparation | Verified artifacts and all G01–G14 evidence; owner approval to publish |
| AZP-15.02 | Independent lab reproduction and GA decision | Release gate PASS; public visibility verified before GA |
| AZP-16.01 | Patch cadence, security response, compatibility support | First patch and published version support policy |
| AZP-16.02 | Technical debt register, issue triage, adoption feedback | Tracked owner/priority/evidence; documented maintenance cadence |

## Definition of done
Every task must have a reviewed change, reproducible positive and negative tests, no sensitive fixture content, updated documentation, exact tested commit and green hosted CI. Record remaining limitations. Scope-related work must stay strictly within explicitly authorized local synthetic labs. Publication, credentials, network-enabled testing and infrastructure changes require the relevant gates; do not treat a task checklist as evidence.

## Q0 acceptance checkpoint

See [Q0_ACCEPTANCE.md](Q0_ACCEPTANCE.md) for Q0-01–09, evidence, commands and blocked items. Seven targeted tests of the new harness passed; full-suite and hosted acceptance remain unverified.

## Q1 preliminary review checkpoint

Track Q1-F01–F03 and Q0-F01 in Q1_SAFETY_REVIEW.md. Twenty-six focused tests pass; full independent acceptance is pending. AZP-05B remains blocked.

## Q2 public alpha checkpoint

Track Q2-01–12 in Q2_PUBLIC_ALPHA.md. Nine local synthetic tests pass for the history audit and wheel SBOM tools; full private history audit and real candidate packaging/install evidence remain outstanding.

## Q2-H acceptance checkpoint

See Q2_H_ACCEPTANCE.md for Q2-H01–09. Actual local full-suite and core wheel install evidence, corrected matrix determinism test; complete history/privacy/IP, full sdist, independent QA, hosted and release gates still blocked.

## Alpha gate checkpoint

See ALPHA_RELEASE_GATE.md. Added exact candidate evidence validator, distribution source checker, 21 focused tests and complete six-pattern screening of the enumerated branch-reachable file blobs. Current release state NO-GO; prioritize independent acceptance and infrastructure, not more feature phases.

## Offline build and QA checkpoint

See OFFLINE_BUILD_AND_QA.md. Trusted exact-tree build helper, canonical sdist, four new tests, synthetic integration and targeted advisory review completed. Obtain complete clean clone and patched/reviewed build tools; run full artifact/SBOM/advisory and independent OS checks, owner signoff and deferred CI before publication.

## AZP-06 checkpoint

AZP-06.01–02 offline synthetic scope implemented: fixed/fault-seeded role/ownership/tenant lab, explicit resource/effect checks, schema, CLI and fixture corpus with allow/deny controls and ground-truth counts. 13 new tests, 157/157 local full extras, 146 core passes plus 11 optional skips. See SEMANTIC_FIXTURES.md. Actual HTTP adapter, real response extraction, independent benchmark and full acceptance remain pending. Next offline phase AZP-07; live transport remains gated.

## AZP-07 checkpoint

Offline synthetic portion of AZP-07.01–02 implemented: persona and metadata contracts, token purpose, issuer/audience/subject/scope/nonce, temporal and revocation/replacement fixture cases, claim-value omission, CLI and schema. Local issuer, real credential handling and scoped transport not implemented. 19 built-in cases, 14 new tests; full reconstructed 171 extras passes, 159 core passes plus 12 optional skips. See AUTHN_CONTRACTS.md. Next offline phase AZP-08.

## AZP-08 checkpoint

Offline synthetic scope of AZP-08.01–02 implemented: property read/write controls, full state/effect checks, explicit synthetic consent, reset per case, actor-scoped replay and stale revision schedule. 17 focused tests pass; 3 CLI integration tests added but unexecuted. See MUTATION_FIXTURES.md. Real property observations, external consent/rollback and concurrent race evidence remain outstanding. Next offline phase AZP-09.

## AZP-09 checkpoint

Offline three-domain-engine portion of AZP-09.01–02 implemented: serial orchestration, versioned SDK/manifest, deterministic case and finding identities, evidence normalization/verification, scope-aware comparison, declared control gates. 33 focused/inherited tests pass; 36 fixed cases and eight seeded failure cases detected. See ORCHESTRATION.md. Primary CLI/full-suite, other existing engine adapters, independent SDK compatibility and hosted acceptance remain pending. Next offline phase AZP-10.

## AZP-10 checkpoint

Offline reporting candidate: JSON/SARIF/JUnit/HTML/evidence rendering, gate-aware executive and comparison summaries, contextual OWASP tags, assertion-vulnerability separation, deterministic fingerprints, escaping/CSP, report schema and integration guidance. 51 focused/inherited tests pass (18 new). Primary CLI/full suite and formal SARIF/consumer validation, independent browser review and hosted acceptance remain pending; no live output or publication. See REPORTING.md. Next offline candidate AZP-11.

## AZP-11 checkpoint

Read-only local dashboard candidate implemented: verified snapshot, overview, coverage and findings navigation/filtering, baseline and evidence views, four export formats, responsive accessible markup and local capability/request restrictions. 63 focused/inherited tests pass, loopback HTTP and static Chromium rendering checked. Browser-to-server E2E blocked by environment policy; full primary CLI, independent browser/accessibility/security and hosted acceptance pending. See DASHBOARD.md. Next AZP-12.

## AZP-12 checkpoint

Local performance candidate implemented: fixed 36/1,026-case workloads, child deadline, measured latency/CPU/heap metrics, budget checks, integrity, baseline comparison, optional structured events and standalone metrics HTML. 12 focused tests passed; actual 10 standard and five large samples recorded. Hard OS memory limits, system CPU utilization, signal-driven cancellation test, full suite and independent benchmarks remain open. See PERFORMANCE.md.

## AZP-13 checkpoint

Offline supply-chain candidate implemented: trusted SHA-256 lock and wheelhouse closure, strict RECORD/member checks, bundle digest/identity, build version floors and preflight. 23 focused tests pass; old installed toolchain rejected. Full real wheelhouse, current advisory/license/vendor review, final artifacts, SBOM official validation, signed provenance, CI pins and independent acceptance remain pending. See SUPPLY_CHAIN.md. Next AZP-14.

## AZP-14 checkpoint

Portable developer launcher and guides implemented; eight new tests and 98 inherited tests pass locally. README and contributor/install docs aligned with AZP-13. Complete checkout, actual platform-specific locks, Windows/macOS/Python 3.11, final artifacts, complete regression, independent reviews and deferred CI remain open. See PORTABILITY.md. Next AZP-15 acceptance; no automatic public release.

## AZP-15 checkpoint

See FINAL_ACCEPTANCE.md for all 15 tasks and closure criteria. Snapshot verifier/manifest implemented and tested, remote baseline inventory verified, 117 focused tests pass, core 91 pass/26 skips, current-source pattern screen completed. Local snapshot incomplete (22/145), build preflight blocked, final artifacts/complete regression/independent reviews/CI and merge remain open. NO-GO; finish acceptance, not additional feature development.
