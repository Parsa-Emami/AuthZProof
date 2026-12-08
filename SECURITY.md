# Security policy

AuthZProof is a defensive authorization regression project. **The v0.1.0 development candidate processes local JSON and optional YAML; it does not implement outbound API testing.** Its optional read-only dashboard listens on IPv4 loopback only. Do not expose it through a tunnel, proxy or port forwarding. Future active testing is permitted only against systems whose owner has given explicit permission, with defined target scope, request budget and stop conditions.

Do **not** post passwords, tokens, personally identifying records or exploitable vulnerability details in a public GitHub issue. Use the repository's private vulnerability reporting feature if enabled, or contact the maintainer through the channels listed on their GitHub profile to coordinate confidential disclosure. No SLA or bounty is promised.

Supported release policy: no packaged release is currently supported; until v1.0.0, only the current development branch is maintained; pre-1.0 APIs may change. Do not use example output as security certification: matching HTTP statuses alone cannot prove BOLA or BFLA absence, response-body non-disclosure, mass-assignment defenses, CSRF safety or token correctness.

Threat controls (planned): allowlisted targets with proof of authorization; no public-internet scanning by default; no raw credential logs; bounded rate/concurrency/time; network requests disabled until explicit safe opt-in; redaction; encrypted local temporary secrets; no scope bypasses; synthetic fixtures by default. See [threat model](docs/THREAT_MODEL.md) and [roadmap](ROADMAP.md).

For public alpha, verify private vulnerability reporting and maintainer contact before publication. Never attach raw history scan results or unredacted findings to public Issues. No live HTTP is implemented.

## Release audit handling

Keep detailed history reports, external advisory results, private API definitions and audit material in ignored private-audit storage. Public CI emits only aggregate findings counts; do not attach private reports to Issues or PRs. See [security audit and limitations](docs/FINAL_03_SECURITY_AUDIT.md). The private vulnerability reporting setting and independent disclosure route still require owner verification.

Alpha candidate version 0.1.0a1 is not a supported released package until official publication. See [maintenance policy](docs/MAINTENANCE.md) for scope and best-effort handling; do not assume any SLA or private reporting feature activation.
