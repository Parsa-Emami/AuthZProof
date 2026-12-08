# Threat Model — AuthZProof

## Assets and trust boundaries

Assets: authorized API test tokens, tenant fixtures, endpoint schemas, policy truth source, result records, execution budgets and test-scope manifest. Boundaries: local filesystem (trusted only to limited extent), untrusted OpenAPI/policy JSON, CI output, mock lab network (future), and browser/UI (future).

## Threats and controls

| Threat | Risk | Current control | v1 hard gate |
| --- | --- | --- | --- |
| Scanning an unauthorized target | Intrusion, abuse | **No HTTP client exists** | Explicit signed/approved scope, private-lab allowlist, DNS/redirect/IP validation, max request budget, kill switch |
| Secret/token leakage | Credential compromise | Observation input rejects headers/bodies | Memory-only or encrypted local test tokens, redacted logs, output review, retention limit |
| Hostile OpenAPI input | Memory/CPU and output injection | 2 MiB input cap, case cap, safe identifiers | Schema/parsing time bounds, fuzz tests, HTML escaping, no unsafe YAML tags |
| Misleading security certification | False reassurance | README and JSON report explicitly say `offline_http_status_only` | Semantic assertions, negative controls, coverage/false-negative methodology, conservative severity |
| BOLA/BFLA escape | Cross-tenant/read privilege leakage | Offline status expectation only | Authorized app lab verifying resource ownership and body/metadata leakage |
| Replay/mass assignment causing damage | Data corruption | Not implemented | Transaction rollback, synthetic-only canaries, explicit mutation approval and rate cap |
| CI supply-chain compromise | Malicious updates | Small standard-library runtime and MIT license | Pinned dependencies/actions, SBOM, license scan, signed build provenance |
| Report injection | Browser XSS or CSV injection | No HTML/CSV reporters | HTML-escape and spreadsheet neutralization tests |

## Security invariants

- Never send a request by default, even when a spec includes server URLs.
- Never accept a user's possession of an API specification as evidence of permission to test a live deployment.
- Never use other tenants' real records as probes.
- Never promote status-only matches to claims of data-confidentiality proof.
- Every side-effecting future probe is limited to a synthetic rollback-capable environment.
- Stop, report and retain no sensitive samples if scope, rate or privacy conditions fail.

## Release blockers

See [RELEASE_GATE.md](RELEASE_GATE.md). A completed test suite does not substitute for a code audit, rights/licensing review or authorized independent reproduction.

## AZP-04 offline preflight boundary

The scope manifest digest is not authentication or a signature. Literal loopback is not proof of ownership; require independently authorized isolated fixtures. No network operation is possible through the scope command. Stop-file and expiry checks cover simulated case boundaries only; real peer verification, proxy/redirect refusal, in-flight cancellation, atomic budgets and revocation must be enforced separately before any live transport. See SCOPE_GATE.md.

Q1 preliminary review adds manifest drift/reload checks, backwards clock rejection and stop-directory identity checks during offline simulation. Local state races remain possible; no atomicity or runtime transport guarantee. See Q1_SAFETY_REVIEW.md.

AZP-06 synthetic semantic inputs accept bounded invented case/resource IDs and effect counts only. Unknown fields, duplicate IDs, missing observations, incorrect expectations and absent control categories are rejected or reported as non-passing. Resource IDs are omitted from output; case IDs remain visible. Prefix validation is not data classification, and a dishonest or incomplete observation can yield a misleading pass. No external communication, actual effect observation or enforcement. See SEMANTIC_FIXTURES.md.

AZP-07 accepts only synthetic metadata and explicitly simulated signature condition; the flag is not authenticated evidence. No JWT parser, cryptographic verification, issuer network access or real credentials. Token/claim values omitted from output, synthetic case IDs remain. Explicit time and revocation declarations are not real-time enforcement. Never use a simulated pass for actual authentication or authorization. See AUTHN_CONTRACTS.md.

AZP-08 mutation consent only permits numeric state changes in an isolated synthetic model. Static policy, bounded steps, complete expected state and fixed diagnostic codes reduce accidental exposure; case IDs remain visible. No external state, credentials, concurrency/transaction guarantees or enforcement. Fixture authors can supply incorrect expectations; no real-world security proof. See MUTATION_FIXTURES.md.

AZP-09 evidence hashes are structural integrity checks, not signatures or proof of execution. Use trusted baselines and preserve build provenance separately. Input changes/removals fail comparison; expected denials are not findings. Raw values omitted, but job IDs visible and hashes of low-entropy case IDs are not anonymization. No arbitrary adapter dispatch, network or persistent mutation. See ORCHESTRATION.md.

AZP-10: ordinary reports use checked case/reason records and hashed job labels; low-entropy hashes are not anonymization. Evidence export retains original job IDs. HTML escapes dynamic values and uses a restrictive CSP with no script/external assets. XML is produced with ElementTree. Structural evidence integrity is not signed provenance, and synthetic assertion errors do not establish vulnerability severity. Independent browser and consumer checks pending. See REPORTING.md.

AZP-11 dashboard explicitly binds IPv4 loopback, uses a private random capability URL, strict Host/Origin/fetch-site checks, GET-only routes, security headers, escaping and disabled access logging. This is not user authentication or a production web server. Never forward the URL or expose via proxy/tunnel. Terminal/browser history and hostile local processes remain risks; timeout is inactivity not a total deadline. No raw evidence served. See DASHBOARD.md.

AZP-12 benchmarks execute only built-in workloads in trusted Python subprocesses. Deadline bounds child waiting; allocation and latency budgets are observed gates, not a sandbox or OS resource limit. Reports are unsigned structural digests and environment summaries, not proof of execution. See PERFORMANCE.md.

AZP-13: lock and bundle verification require externally trusted digest and trusted read-only local directories. No installation/execution of wheel content, no proof of provenance or authenticity; hash agreement alone cannot establish safety. Native/vendored graph, current advisories, actual installed files, TOCTOU and hostile OS remain separate risks. See SUPPLY_CHAIN.md.

## FINAL-03 release boundary

Tracked-path guard no longer exempts vendor/node_modules and rejects private-audit, wheel-test, key material filenames and other sensitive paths. Full local reachable history pattern scanning now has count-only public CI output, disables Git replace objects, rejects replace refs and non-commit-rooted refs, and counts commit/tag email fields without exposing addresses. A metadata count is a privacy review prompt, not a credential finding. No scan certifies secret absence or IP ownership. The advisory evidence gate rejects missing/skipped/drifted package coverage without printing vulnerability details; independent security and legal review remain required.
