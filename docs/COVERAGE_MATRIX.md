# Security Coverage and Claims Matrix

| Risk / guidance | v0.1.0 status | Planned proof mechanism | Non-claim |
| --- | --- | --- | --- |
| OWASP API1 — Broken Object Level Authorization | **Status-only expectation labels** | Synthetic object owner mismatch plus semantic response assertions, tenant fixtures, positive/negative controls | 404 does not prove absence of leaks |
| OWASP API5 — Broken Function Level Authorization | **Status-only expectation labels** | Role/permission matrix with denied privileged actions on approved lab | One 403 does not prove all functions protected |
| OWASP API3 — Broken Object Property Level Authorization | Not implemented | Redacted field-level view/update assertions, mass-assignment canaries | No current field-level analysis |
| Authentication and OAuth2/OIDC scopes | Not implemented | Synthetic Keycloak persona and claim/expiry/issuer/scope tests | No token verification today |
| Replay and idempotency | Not implemented | Synthetic nonce/key reuse and one-effect race test | No guarantee about replay today |
| Cross-tenant data isolation | **Expectation only** | Multi-tenant object IDs and response-body/metadata semantic assertions | Status comparison is not isolation proof |
| CI regression evidence | **JSON / SARIF status mismatch** | Case-level sanitized evidence, policy versioning and coverage | Current SARIF signals regression, not proven exploit |
| General vulnerability scanning | Out of scope | Dedicated security audits | Not a universal scanner/SIEM/DAST replacement |

References for implementation planning: OWASP API Security Top 10 2023 (`https://owasp.org/API-Security/editions/2023/en/0x11-t10/`), OWASP ASVS (`https://owasp.org/www-project-application-security-verification-standard/`), OpenAPI 3.1 (`https://spec.openapis.org/oas/v3.1.1.html`) and SARIF 2.1.0 (`https://docs.oasis-open.org/sarif/sarif/v2.1.0/sarif-v2.1.0.html`). This table does not imply compliance or certification.
