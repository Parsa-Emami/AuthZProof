# AZP-03 — Authorization expectation matrix

Implementation candidate, not a live scanner. JSON-only, standard library, offline. Matrix v1 is a separate input contract; existing policy v1 and observations v1 remain compatible.

## Model

Declare synthetic actors (one role, tenant, string attributes, explicit scopes), resources (tenant, nullable owner, string attributes), operation-to-resource associations and actor-to-resource relation edges. All IDs are opaque synthetic identifiers. Rules explicitly name operations, model, expected outcome/status and test intent. All selectors are conjunctive: role membership, required scope subset, exact attribute equality, same/cross tenant, owner/non-owner/unowned and optional direct relation edge. Empty role/scope/attribute predicates impose no constraint. A missing attribute does not match a positive predicate. RBAC requires roles; ABAC requires at least one non-role predicate; ReBAC requires a direct declared relation. No hierarchy, graph traversal, policy expression evaluation, wildcard permission, implicit deny, role inheritance or real JWT validation.

Each declared operation-resource pair is crossed with all declared actors. Matching rules with identical outcome/status/intent agree; conflicting rules produce conflict, not precedence. No match means unknown. No rule automatically grants or denies access. Case IDs use full SHA-256 of the version/operation/actor/resource tuple, independent of input ordering and policy outcome. The digest of rows, generated policy and excluded operations changes when represented expectations or rule matches change; this is not a signed attestation or a full source-document hash.

Coverage is resolved / declared candidate count, not code coverage, exercised security coverage or evidence of isolation. Excluded OpenAPI operations, unused rules, unknowns, conflicts and per-operation allow/deny control presence are explicit. The example intentionally contains gaps: 24 candidates, 20 resolved, 6 allow, 14 deny, 4 unknown; 83.33% expectation coverage. Full control presence does not eliminate unknowns. Controls are planned expectations only, not executed.

Policy export refuses conflicts, empty output and incomplete scope/expectations by default. Explicit partial export permits only resolved cases and must not be treated as complete. Retain the matrix report to map opaque actor/resource IDs to generated policy case IDs; policy v1 contains role/tenant only and cannot independently express resource binding or live evidence. AZP-04 and AZP-05 must preserve these bindings, require approved lab scope, and must not infer executable requests from this report.

## Commands

```sh
authzproof schema matrix
authzproof matrix --spec examples/openapi.json --matrix examples/matrix.json
authzproof matrix --spec examples/openapi.json --matrix examples/matrix.json --require-complete
authzproof matrix --spec examples/openapi.json --matrix examples/matrix.json --format policy --allow-partial
```

Report mode returns 1 for conflicts or incomplete expectations/controls when --require-complete is set; otherwise 0. Invalid inputs or blocked policy export return 2. Policy export with --require-complete requires both complete expectations and both controls per scoped operation. Never use shell redirection to overwrite the input file.

## Bounds and acceptance

2 MiB JSON input, 64 depth, 500 actors/resources/rules/operation scopes each, 5,000 relations, 32 attributes/scopes, 10,000 candidate rows, 1,000,000 rule evaluations. Output policies must fit the existing 2 MiB input budget. Schema checks structure; runtime also checks referential integrity, unique IDs, budgets, model requirements and integer status encoding. No real credentials, traffic, PII or customer schemas.

Tests cover golden counts, RBAC/ABAC/ReBAC, scopes/ownership, deterministic IDs, policy mutations, contradictions, unknowns, omitted operations, budgets, schema, CLI and v1 policy verification roundtrip. Full suite and hosted CI acceptance pending. Maintain MIT/free/self-hosted commitment and public release gates in PUBLIC_RELEASE_PLAN.md.

## Targeted local evidence (2026-11-25)

Linux, Python 3.13.5. Eleven targeted unittest harness checks passed (golden counts, role/attribute/scope/direct relation matching, ownership, stable ordering, mutation digest, conflict rejection, partial export, unknown handling, excluded operations, invalid input and candidate budget). The exact matrix module and synthetic fixture were reconstructed locally and checked with git hash-object against GitHub:

- matrix.py: 33421afb3ad7b4bfac13d9c3b8aa7d4d491d61f1
- matrix.json: 970db2bc0962d4f79cab589bd6a4b9bcb285c3c0

The harness used copied relevant inherited validation functions and an explicit operation registry from the synthetic spec, not a full clean clone or the repository test suite. The matrix module compiled successfully. Repository CLI integration, bundled schema validation, full regression suite, packaged install and hosted checks are not certified by this harness. Retain candidate status until the exact SHA passes full CI and prior phase gates.
