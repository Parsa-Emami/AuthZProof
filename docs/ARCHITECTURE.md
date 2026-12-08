# Architecture and Contracts

## v0.1.0 offline vertical slice (implemented)

```mermaid
flowchart LR
    A[OpenAPI 3.1 JSON] --> D[Validate operation IDs]
    B[Policy JSON cases] --> E[Validate scenarios]
    D --> E
    E --> P[Plan output]
    C[Recorded status JSON] --> V[Strict observations]
    E --> R[Offline exact-status comparator]
    V --> R
    R --> O[JSON or SARIF report]
```

No outbound HTTP, credential ingestion or token storage exists in the shipped Python runtime. `core.py` is a pure local parser/verification engine. `cli.py` is the command boundary. Strict identifiers prevent injection into diagnostic formatting. Inputs have a 2 MiB per-file limit and policies have a 10,000-case cap. Observation rows contain only `case_id` and numeric `status`, deliberately excluding response bodies and headers.

**Inputs:** OpenAPI 3.1 JSON with paths and distinct operation IDs; policy version `1` with `cases` containing `id`, `operation_id`, `test_type`, `actor` (role/tenant_id), `target_tenant_id`, `allowed`, `expected_status`; observations version `1` with `case_id` and `status` only. Denials require expected `401/403/404`, allowed cases require `2xx`. A policy expectation is authored by a human; it is not inferred from an API endpoint or role label. Missing observations count as failures.

**Outputs:** Markdown or JSON matrix from `plan`, JSON report and SARIF 2.1.0 from `verify`; `0` success, `1` mismatches, `2` invalid input. SARIF currently represents only unexpected/missing status regressions, never a confirmed exploit or full vulnerability scan.

AZP-00-H tightens JSON ingestion: bounded binary reads, depth limit 64, strict UTF-8, duplicate member/non-finite number rejection and controlled malformed input errors. Policy and observation documents reject unexpected fields. OpenAPI is still a limited operation registry, not a full schema validator.

AZP-02 adds a bounded OpenAPI 3.0/3.1 registry, optional restricted YAML loader, same-document pointer validation, declaration provenance and bundled v1 schemas. See [contracts](CONTRACTS.md) for limits and migration behavior. The implementation remains offline; server provenance is not authorization.

AZP-03 adds an offline matrix compiler: explicit synthetic declarations and operation-resource scope produce a deterministic report and guarded v1 policy export. See [MATRIX.md](MATRIX.md). Unknown/conflict rows do not become executable cases; actor/resource bindings remain in the report and require future scope enforcement.

AZP-04 adds an offline preflight that binds the matrix/registry to a reviewed manifest and restricts local synthetic scope. It emits no execution permit and performs no network activity. See [SCOPE_GATE.md](SCOPE_GATE.md) for trust boundaries and future transport requirements.

AZP-05A adds a separate offline synthetic fixture simulator with bounded virtual timing and fault outcomes. It has no HTTP transport, credential handling or permission to execute. See [FIXTURE_TRANSPORT.md](FIXTURE_TRANSPORT.md). The network-dependent AZP-05B remains blocked by prior acceptance and independent review.

## Target v1.0 architecture (NOT IMPLEMENTED)

```mermaid
flowchart TD
    S[OpenAPI + expected policy] --> M[Test planner]
    A[Authorized target scope manifest] --> G{Safety gate}
    M --> G
    G -->|Denied| X[Refuse with reason]
    G -->|Explicit lab approval| E[Bounded local HTTP executor]
    P[Test-only ephemeral personas] --> E
    E --> N[Semantic negative + positive assertions]
    N --> R[Redacted evidence store]
    R --> V[JSON / SARIF / JUnit / offline UI]
```

The network executor must not be implemented without scope enforcement, DNS+redirect protection, timeouts, rate budgets, cancellation, secrets-redaction and synthetic fixtures. The project must avoid claiming the HTTP status-only proof can establish confidentiality, isolation or authorization policy correctness.

## Change control

ADR required for new network surface, secret storage mechanism, OAuth integration, cloud dependency, fixture mutation, or change of license. Every feature links a negative control, a passing control, and reproducible evidence. Architecture remains CLI-first; UI is optional, hosted SaaS is not mandatory.

AZP-06: `semantic.py` implements a separate v1 synthetic semantic fixture evaluator and in-memory lab. CLI `semantic` selects a built-in lab variant or one local fixture; `schema semantic` exposes the structural contract. Existing policy, matrix and status-only verification interfaces remain unchanged. Synthetic observations contain IDs/status/count only; independent extraction, live execution and orchestration remain future work. See SEMANTIC_FIXTURES.md.

AZP-07: `authn.py` evaluates separate versioned synthetic authentication metadata and persona/case expectations; `authn --lab` or `--fixture` and `schema authn` expose the offline module. Reuses bounded input and synthetic ID/integer helpers; no external dependency or actual authn protocol. Results contain case-level decisions and fixed reasons, no claim values. See AUTHN_CONTRACTS.md.

AZP-08: mutation.py adds a separate v1 synthetic fixture evaluator with one in-memory state and actor-scoped key cache per case. Ordered read/write steps compare status, visible/changed fields, complete post-state and cumulative revisions/effects. No transport or storage; CLI mutation selects fixed/fault-seeded built-in lab or custom fixed-model fixture. See MUTATION_FIXTURES.md.

AZP-09: orchestration.py exposes SDK contract v1 for three closed synthetic adapters. Jobs are independent and serial; normalized case/reason records feed deterministic evidence aggregation and checked baseline comparison. No dynamic adapters, live transport or cross-engine state. See ORCHESTRATION.md.

AZP-10: reporting.py verifies orchestration evidence before building a gate-aware normalized report; five renderers emit JSON, SARIF, JUnit, HTML or verified evidence. Ordinary outputs hash job labels; evidence export preserves original logical content. No network or publishing adapter. See REPORTING.md.

AZP-11: dashboard.py prepares an immutable-in-practice read-only report snapshot and four export payloads at launch, serves bounded allowlisted GET views over loopback using the standard library. No live scanner adapter, data upload, browser scripting or persistent state. See DASHBOARD.md.

AZP-12: performance.py measures fixed synthetic orchestration workloads in trusted child processes; checked JSON summaries and static HTML are local artifacts. No dynamic adapter or telemetry. See PERFORMANCE.md.
