# Security Coverage and Claims Matrix

| Risk / guidance | v0.1.0 status | Planned proof mechanism | Non-claim |
| --- | --- | --- | --- |
| OWASP API1 — Broken Object Level Authorization | **Offline synthetic resource assertions and controls (AZP-06)** | In-memory owner mismatch and explicit resource expectations; actual response extraction and authorized lab remain pending | 404 does not prove absence of leaks |
| OWASP API5 — Broken Function Level Authorization | **Offline synthetic role/effect assertions (AZP-06)** | In-memory role model and simulated effects; approved live lab remains pending | One 403 does not prove all functions protected |
| OWASP API3 — Broken Object Property Level Authorization | **Offline synthetic property assertions (AZP-08)** | Invented read/write policy, field-set and full post-state checks; actual API adapter remains pending | No current field-level analysis |
| Authentication and OAuth2/OIDC scopes | **Offline synthetic claim contracts (AZP-07)** | Purpose, issuer, audience, subject, scopes, nonce and virtual lifetime/revocation checks | No real token, JWT signature or IdP verification |
| Replay and idempotency | **Offline serial synthetic replay (AZP-08)** | Actor-scoped keys, one-effect checks and stale revisions; actual concurrent and persistent replay guarantees pending | No guarantee about replay today |
| Cross-tenant data isolation | **Offline synthetic tenant resource assertions (AZP-06)** | Multi-tenant synthetic IDs and exact/subset resource-set checks; actual response metadata assertions pending | Status comparison is not isolation proof |
| CI regression evidence | **JSON / SARIF status mismatch** | Case-level sanitized evidence, policy versioning and coverage | Current SARIF signals regression, not proven exploit |
| General vulnerability scanning | Out of scope | Dedicated security audits | Not a universal scanner/SIEM/DAST replacement |

References for implementation planning: OWASP API Security Top 10 2023 (`https://owasp.org/API-Security/editions/2023/en/0x11-t10/`), OWASP ASVS (`https://owasp.org/www-project-application-security-verification-standard/`), OpenAPI 3.1 (`https://spec.openapis.org/oas/v3.1.1.html`) and SARIF 2.1.0 (`https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html`). This table does not imply compliance or certification.

AZP-06 is limited to declared synthetic observations and a deterministic in-memory fixture corpus; see [semantic fixtures](SEMANTIC_FIXTURES.md). Four seeded faults detected out of ten cases in the faulty variant; no general accuracy or real API coverage inferred.

See [authentication contracts](AUTHN_CONTRACTS.md): 19 deterministic synthetic cases, no actual authentication or general accuracy claim.

AZP-08 models seven synthetic cases and nineteen steps, four seeded faulty cases detected. See [mutation fixtures](MUTATION_FIXTURES.md). No live BOPLA or actual concurrency coverage claimed.
