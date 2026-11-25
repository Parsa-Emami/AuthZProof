# Security policy

AuthZProof is a defensive authorization regression project. **v0.1.0 only processes local JSON and optional YAML and does not make network requests.** Future active testing is permitted only against systems whose owner has given explicit permission, with defined target scope, request budget and stop conditions.

Do **not** post passwords, tokens, personally identifying records or exploitable vulnerability details in a public GitHub issue. Use the repository's private vulnerability reporting feature if enabled, or contact the maintainer through the channels listed on their GitHub profile to coordinate confidential disclosure. No SLA or bounty is promised.

Supported release policy: until v1.0.0, only the current development branch is maintained; pre-1.0 APIs may change. Do not use example output as security certification: matching HTTP statuses alone cannot prove BOLA or BFLA absence, response-body non-disclosure, mass-assignment defenses, CSRF safety or token correctness.

Threat controls (planned): allowlisted targets with proof of authorization; no public-internet scanning by default; no raw credential logs; bounded rate/concurrency/time; network requests disabled until explicit safe opt-in; redaction; encrypted local temporary secrets; no scope bypasses; synthetic fixtures by default. See [threat model](docs/THREAT_MODEL.md) and [roadmap](ROADMAP.md).

For public alpha, verify private vulnerability reporting and maintainer contact before publication. Never attach raw history scan results or unredacted findings to public Issues. No live HTTP is implemented.
