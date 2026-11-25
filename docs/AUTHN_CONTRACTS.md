# AZP-07 — Synthetic OAuth2/OIDC contract verification

Status: locally tested offline development candidate. This is not a standards-compliant token verifier, authorization server, relying party or OAuth client. AZP-05B live transport, independent safety review and final release acceptance remain blocked.

## Usage

```sh
PYTHONPATH=src python -m authzproof authn --lab
PYTHONPATH=src python -m authzproof authn --fixture examples/authn.json
PYTHONPATH=src python -m authzproof schema authn
```

Use an editable install or set PYTHONPATH according to the operating-system shell. Exit 0 means all declared expectations matched and both token purposes have positive and negative controls. Exit 1 means a decision mismatch or missing controls. Exit 2 means invalid input. A correctly denied synthetic case is a passing regression test, not a failed authentication.

## Contract and boundaries

The v1 document contains version, mode (synthetic), personas, tokens and cases. Personas bind unique invented subjects to fixture IDs. Tokens are metadata records, not serialized tokens. Token fields: id, kind (access or id), issuer, audiences, subject, scopes, iat, nbf, exp, revoked_at, nonce and signature_ok. The last field is a caller-supplied simulated condition, never a cryptographic result. Cases bind persona_id and token_id, purpose, expected issuer/audience, required_scopes, nonce, now and expected_allowed. All identifiers require the synthetic- prefix and a bounded ASCII pattern. Case IDs are output; token and persona metadata values are omitted. Prefix validation is not data classification. Never put real credentials or personal data into fixtures, even if they match the syntax. Raw token/header/body fields are rejected. No real secret storage, key management, JWT parser, signing, discovery, JWKS, introspection, PKCE, token endpoint, refresh exchange, nonce replay cache, session or real issuer implementation. No clock access; explicit virtual time makes runs reproducible.

Strict teaching profile: exact single audience, matching issuer and persona subject, matching token purpose, required scope subset for access, nonce must be absent for access and match the expected nonce for ID, no access scopes on ID. Time rules are integers, iat <= nbf < exp, maximum lifetime 3600 seconds, no clock skew, iat and nbf inclusive, exp and revoked_at exclusive validity boundaries (denied at or after the timestamp). These restrictions are chosen for the fixture profile, not universal OAuth/OIDC requirements. Revocation is a declared timestamp; a replacement token is another fixture record. No actual rotation or revocation protocol. Structural schema and runtime cross-reference/relational checks complement each other. Bounded input: existing 2 MiB/depth 64 JSON loader, maximum 500 rows per table, 16 audiences and 32 scopes, duplicates and unknown references rejected. Invalid or incomplete coverage cannot create a passing CLI result.

## Built-in corpus

19 deterministic cases: five expected allows and fourteen expected denials. Access: valid, issuance boundary, expiry boundary, before issuance, wrong issuer, wrong audience, multiple audiences (unsupported profile), subject mismatch, missing scope, simulated invalid signature, excessive lifetime, before/at revocation, replacement valid and ID-as-access. ID: valid sign-in metadata, wrong nonce, missing nonce, access-as-ID. All 19 match their declared expected decisions. Custom example contains four cases, all pass. Tests also alter metadata to cause regression failures, check reason codes, reject duplicate/raw/oversize inputs, validate schema and CLI, and check deterministic ordering and claim-value omission.

No empirical accuracy claim, external IdP compatibility claim, real OAuth2/OIDC security assurance or certification. A malicious fixture author can misrepresent inputs or expected decisions. The reported coverage counts declared cases, not actual attack or endpoint coverage. Later phases must separately address real protocol and cryptographic verification with independent safety acceptance; do not promote simulated signature flags to trusted authentication decisions.

## Evidence

14 new test methods passed, full reconstructed check 171/171 with zero skips, core-only 159 passes with 12 expected optional skips; both commands exited 0 on Linux/Python 3.13.5. Eight source/schema/CLI/test/example/packaging blobs match the locally tested content; see release/AZP07_LOCAL_EVIDENCE.json. Wheel validation now requires the added module and schema. No new mandatory dependencies, no final artifact build, independent test, full remote clone, hosted CI, merge, public release or network execution. Actions remediation deferred.
