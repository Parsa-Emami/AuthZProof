# AuthZProof

**Open-source, local-first authorization regression evidence for APIs.**  
MIT licensed · Python 3.11+ · No paid APIs · No cloud account · No runtime dependencies for the JSON-only offline CLI; optional OSS YAML support.

> **Status: v0.1.0 development foundation — not a production scanner or security certification.** This repository currently checks *recorded HTTP statuses* against an explicit authorization policy and OpenAPI 3.0/3.1 JSON or optional YAML operation IDs. It **does not send any HTTP requests**, prove tenant data isolation or detect BOLA/BFLA automatically. A complete, opt-in authorized API testing engine is planned in [ROADMAP.md](ROADMAP.md).

## The problem

An API endpoint returning HTTP 200 for one role and 403/404 for another is a contract that can regress. AuthZProof makes these expectations explicit, traceable and reviewable in a deterministic, fully offline workflow. Later releases will verify authorized test deployments with safe active probes and sanitized evidence rather than treating status codes as proof of security.

## Quick start — offline demo

No third-party packages, API keys or network access are needed. From the repository root:

```sh
# On Linux/macOS; on Windows PowerShell use $env:PYTHONPATH="src" first.
PYTHONPATH=src python -m authzproof doctor
PYTHONPATH=src python -m authzproof plan --spec examples/openapi.json --policy examples/policy.json
PYTHONPATH=src python -m authzproof verify --spec examples/openapi.json --policy examples/policy.json --observations examples/observations-pass.json
PYTHONPATH=src python -m authzproof verify --spec examples/openapi.json --policy examples/policy.json --observations examples/observations-fail.json --format sarif
```

The final command intentionally exits with **code 1** (two failing cases: one unexpected 200 in a synthetic cross-tenant case, one missing observation). The successful fixture exits **0**; invalid inputs exit **2**. No response body, token or header fields are accepted in observation files.

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
```

Optional installation (requires fetching the open-source `setuptools` build dependency if not cached): `python -m pip install -e .`, then `authzproof doctor`.

Portable local verification: `python scripts/check.py` (Python 3.11+). For exact committed-tree verification use `python scripts/acceptance.py --commit FULL_SHA` (add `--require-extras` in a test-extra environment). See [Q0 acceptance](docs/Q0_ACCEPTANCE.md). Hosted CI remains unverified; see [foundation hardening status](docs/FOUNDATION_HARDENING.md). The repository is currently private with MIT-licensed source; public distribution is planned, not completed.

## What exists today

- OpenAPI **3.0.x/3.1.x JSON** and optional restricted YAML registry with duplicate operation-ID checks and bounded same-document references.
- Bundled v1 JSON Schemas, deterministic canonicalization and server declaration provenance (no raw URLs in inspect output).
- Explicit offline RBAC/ABAC/direct ReBAC expectation matrix with unknown/conflict states and guarded v1 policy export; see [matrix contract](docs/MATRIX.md).
- Offline safety scope preflight with explicit confirmation, loopback-only origin, allowlist, expiry and stop-file checks; see [scope gate](docs/SCOPE_GATE.md). A dry-run pass never authorizes live execution.
- Offline synthetic outcome simulation (virtual timeout, budget, cancellation and mismatch); see [fixture transport](docs/FIXTURE_TRANSPORT.md). Not an HTTP client.
- Strict, finite JSON policy cases (operation, role, actor/target tenant, expected status, intent label).
- Offline exact status comparison, missing-case detection and nonzero exit on failures.
- Machine-readable JSON and SARIF 2.1.0 for CI annotation; synthetic failing and passing fixtures.
- Small, dependency-free implementation and runnable `unittest` suite.

**Not available yet:** full OpenAPI schema validation, external reference resolution, live API network client, automatic actor-token provisioning, response-body leakage inspection, mass-assignment/replay mutation engine, executed security coverage metrics, request rate/concurrency limits, web UI, hosted service, public release and threat-model-based security verification. See milestones and release gates below.

Install optional YAML support with `python -m pip install -e '.[yaml]'`; inspect using `authzproof inspect --spec examples/openapi.yaml`. See [input contracts](docs/CONTRACTS.md) for strict limitations. AZP-02 is a development candidate; full acceptance is pending.

## Responsible use

Operate against your own synthetic fixtures or systems for which you have explicit written authorization. Never put real session tokens, credentials, PII, internal URLs or proprietary API definitions into public issues, reports or test fixtures. Status-only checks do not establish that unauthorized responses are free of data leaks. See [SECURITY.md](SECURITY.md).

## Design and documentation

- [Implementation roadmap: AZP-00 through AZP-16](ROADMAP.md)
- [Evidence-led quality roadmap](docs/QUALITY_ROADMAP.md)
- [Public open-source distribution plan](docs/PUBLIC_RELEASE_PLAN.md)
- [Input contracts and schemas](docs/CONTRACTS.md)
- [Task-level implementation backlog](docs/IMPLEMENTATION_BACKLOG.md)
- [Foundation hardening status](docs/FOUNDATION_HARDENING.md)
- [Architecture and data contracts](docs/ARCHITECTURE.md)
- [Threat model and safe testing](docs/THREAT_MODEL.md)
- [Open-source and self-hosting commitments](docs/OPEN_SOURCE_POLICY.md)
- [OWASP coverage scope and boundaries](docs/COVERAGE_MATRIX.md)
- [Public v1.0.0 Go/No-Go acceptance gate](docs/RELEASE_GATE.md)
- [Contributing](CONTRIBUTING.md) · [Code of Conduct](CODE_OF_CONDUCT.md) · [License](LICENSE) · [Changelog](CHANGELOG.md)

## Support and governance

This is a maintainable open-source project and is intentionally **not** a commercial SaaS. Public GitHub hosting is optional for users; all core features must remain self-hostable and portable. See [security policy](SECURITY.md) for private vulnerability reporting. A passing local check or a green CI run is **not** a claim of full API security.

Preliminary safety-review findings and limitations: [Q1 review](docs/Q1_SAFETY_REVIEW.md). Use `python scripts/check.py --require-extras` with test dependencies installed to require zero skipped tests. No live execution.

Public alpha preparation: [English quickstart](docs/QUICKSTART.md), [Q2 audit and release gates](docs/Q2_PUBLIC_ALPHA.md), [declared dependency inventory](docs/DEPENDENCY_INVENTORY.md). No public release or live execution; full audit and clean installs pending.

Local acceptance checkpoint: [Q2-H evidence](docs/Q2_H_ACCEPTANCE.md). Reconstructed baseline runtime and full test inputs yielded 113 full-extras passes after a test-only correction; a repeatable core wheel and fresh Linux install were verified. Full clean clone, hosted CI and public release are not yet accepted.

Alpha release evidence and artifact integrity: [ALPHA_RELEASE_GATE.md](docs/ALPHA_RELEASE_GATE.md). Full local reconstructed checks: 134 tests, zero skips with extras. Hosted and independent acceptance remains pending; no live execution or public release.

Offline semantic fixtures: [AZP-06](docs/SEMANTIC_FIXTURES.md) adds an in-memory fixed/fault-seeded lab and explicit synthetic resource/side-effect checks beyond status-only comparison. Run `PYTHONPATH=src python -m authzproof semantic --lab fixed` or `--lab vulnerable` (intentional failure), or `--fixture examples/semantic.json`. No live requests, actual response parsing or general vulnerability-detection claim. Local reconstructed full-extras check: 157/157; hosted and independent acceptance pending.

Offline authentication contract fixtures: [AZP-07](docs/AUTHN_CONTRACTS.md), `authzproof authn --lab` or `authzproof authn --fixture examples/authn.json`. Synthetic metadata, purpose, claims, time and revocation expectations only; no JWT parsing, cryptographic verification, real issuer or token issuance. Local reconstructed full-extras check: 171/171. No live execution or release.

Offline property and replay fixtures: [AZP-08](docs/MUTATION_FIXTURES.md) models property read/write permissions, atomic rejection of mixed-field requests, scoped idempotency and stale revisions using invented numeric state in memory. Run `authzproof mutation --lab fixed` or `--lab vulnerable` (intentional failure), or `--fixture examples/mutation.json`. No real mutation, concurrent execution or API test. 17 focused local tests passed; integrated and independent acceptance pending.

Unified offline orchestration: [AZP-09](docs/ORCHESTRATION.md) aggregates synthetic semantic, authentication and mutation jobs with deterministic input IDs, case/reason findings, evidence digests and baseline comparison. Run `authzproof orchestration --lab fixed` or `--lab vulnerable` (intentional failure). Standalone module CLI and 33 focused/inherited local tests passed; primary CLI/full-suite acceptance remains pending. No real API execution or signed evidence claim.

Advanced reporting: [AZP-10](docs/REPORTING.md) renders checked orchestration evidence to JSON, locationless SARIF 2.1.0, JUnit XML, self-contained HTML and verified evidence JSON. All findings are synthetic assertions with vulnerability severity unassessed. Use `authzproof report --evidence current.json --format html`; standalone module CLI tested locally. Full checkout/consumer acceptance and release remain pending.

Local read-only dashboard: [AZP-11](docs/DASHBOARD.md). Start `authzproof dashboard --lab fixed`, or supply `--evidence` and optional `--baseline`; open the private loopback URL printed at startup. No remote binding, uploads, raw evidence downloads, JavaScript or new required dependencies. 63 focused/inherited tests pass; full browser-to-server and checkout acceptance remain pending.

Performance and observability: [AZP-12](docs/PERFORMANCE.md) adds bounded synthetic benchmarks, measured wall/CPU time and traced Python allocations, percentile metrics, checked reports, baseline comparison, local HTML and optional structured stderr events. Run `authzproof benchmark --run standard`. No telemetry; focused local tests passed, full checkout acceptance pending.

Supply-chain controls: [AZP-13](docs/SUPPLY_CHAIN.md) verifies separately trusted SHA-256 wheelhouse locks, resolved dependency closure and RECORD membership, plus release-bundle byte integrity. Candidate builds require reviewed setuptools>=84.1.0 and pip>=26.2.0. 23 focused tests pass; actual approved dependency locks, final build, advisory/SBOM and provenance acceptance remain pending.
