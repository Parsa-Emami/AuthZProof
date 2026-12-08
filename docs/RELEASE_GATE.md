# AuthZProof v1.0.0 — Public GA Go/No-Go

**Current state:** Public source visibility observed 2026-12-08; packaged distribution not yet authorized; **NO v1.0.0 release**. Current foundation provides **offline-only status regression**, not a fully implemented authorization scanner. All below v1 gates are **NOT ASSESSED**. Do not label a feature complete or produce a GA tag from scaffolding alone.

Create `docs/release/EVIDENCE.md` in AZP-13, recording for each gate: reviewer, UTC date, tested SHA, tool versions, commands, results, sanitized artifacts, residual risks and link to issue. Only mark PASS with independently reproducible proof.

| Gate | Mandatory acceptance | State |
| --- | --- | --- |
| G01 | License/attribution audit for code, transitive deps, assets and third-party snippets complete; MIT and notices accurate | NOT ASSESSED |
| G02 | Full repo/history, secrets, credential, PII and rights audit; no sensitive data in branch/artifact/release | NOT ASSESSED |
| G03 | Clean public clone builds and runs offline on Linux, macOS and Windows with no paid key or mandatory GitHub account | NOT ASSESSED |
| G04 | OpenAPI schema and authorization policy contracts versioned with backward-compatibility tests | NOT ASSESSED |
| G05 | Outbound network disabled by default; approved-target manifest, DNS/IP/redirect safety and request budgets tested | NOT ASSESSED |
| G06 | Live executor tested exclusively against owner-operated synthetic lab, with scope violation refusals and stop controls | NOT ASSESSED |
| G07 | BOLA/BFLA and scope tests include vulnerable and corrected fixtures, negative and positive controls and semantic assertions | NOT ASSESSED |
| G08 | Test persona secrets redacted, short lived, never written into logs/reports or public CI artifacts | NOT ASSESSED |
| G09 | Mutation/replay/field-access tests limited to safe synthetic state with rollback, idempotency and race evidence | NOT ASSESSED |
| G10 | JSON/SARIF/JUnit/HTML report integrity, no misleading severity/claims, no XSS/CSV injection and no data leakage | NOT ASSESSED |
| G11 | Unit/integration/E2E/security/a11y tests relevant to offered features green on exact release SHA; zero untriaged high/critical exploitable issues | NOT ASSESSED |
| G12 | Reproducible source/sdist/wheel or signed releases, SBOM, license scan, sha256/signature validation and dependency pinning | NOT ASSESSED |
| G13 | Accurate docs, threat model, supported matrix, contributing/security disclosures, known limitations and self-hosted setup | NOT ASSESSED |
| G14 | Independent tester reproduces authorized lab proof from clean clone and validates release artifacts without private credentials | NOT ASSESSED |

**No-Go rule:** any missing mandatory evidence = release blocked; a GitHub Actions green check for v0.1.0 does not satisfy G01–G14. Public repository visibility does not equal GA production readiness.

AZP-15 [final acceptance checkpoint](FINAL_ACCEPTANCE.md) explicitly remains NO-GO for both offline alpha and GA. The developed synthetic modules, local dashboard and reports are not active security-scanner evidence. Do not mark G01–G14 passed based on partial local tests, snapshot inventory or pattern screening. Live executor and actual concurrency/tenant isolation proof remain unaccepted.

FINAL-02 adds structural integration evidence only; see [integrated acceptance](FINAL_02_INTEGRATED_ACCEPTANCE.md). No G01–G14 gate is marked passed by that tool.
