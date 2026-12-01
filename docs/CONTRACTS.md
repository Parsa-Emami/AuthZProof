# AZP-02 — Local input contracts

Implementation candidate; selected module-level tests passed locally against the exact Git blobs listed below. Full-suite and hosted exact-SHA acceptance, dependency review and AZP-00-H infrastructure gates remain outstanding.

## Supported subset

OpenAPI 3.0.x/3.1.x JSON (stdlib only), or YAML via the optional MIT-compatible OSS PyYAML extra. The operation registry is not a full OpenAPI validator. Explicit unique safe operation IDs are required. Paths, operations and policy cases are deterministic by ID; human-authored IDs are retained, not inferred or replaced by hashes. No authorization permissions are inferred.

The parser validates same-document JSON Pointer references only. External/file/HTTP references, unresolved pointers, named anchors, operation references, path-item ref siblings and path-item cycles are rejected. Schema references can be recursive because their targets are checked but never expanded. This conservative input subset also rejects literal external $ref keys in examples; callers can remove unrelated example data locally. Limit: 2 MiB, depth 64, 200,000 structural nodes/events, 10,000 operations/references, 32 path reference hops. YAML rejects anchors, aliases, explicit tags, non-string/duplicate keys, multiple documents and non-JSON scalars. Use quoted numeric mapping keys such as response codes. YAML uses a restricted SafeLoader, not a full YAML 1.2 implementation.

`inspect` reports declared server provenance (document/path/operation or implicit), without raw server URLs. Empty server lists fall back to inherited declarations in this inspection model. This is metadata only, not URL safety validation or execution permission. AZP-04 must independently validate actual approved destinations.

## Versioned contracts

Bundled Draft 2020-12 policy and observation schemas describe v1. The runtime remains dependency-free for JSON and additionally enforces unique IDs, known operation/case references and actual integer HTTP statuses (no booleans or floating-point encodings). JSON Schema alone cannot express all these constraints. Unknown versions fail closed. Migration currently validates and canonicalizes v1 to v1; no invented v2 or lossy conversion. Introduce future versions with explicit migrations and compatibility tests.

```sh
authzproof inspect --spec examples/openapi.yaml
authzproof schema policy
authzproof schema observations
authzproof migrate --spec examples/openapi.json --policy examples/policy.json
authzproof migrate --spec examples/openapi.json --policy examples/policy.json --observations examples/observations-pass.json
python scripts/check.py
```

Provision optional YAML/test dependencies only through the current [reviewed supply-chain process](SUPPLY_CHAIN.md). Source-mode commands via scripts/dev.py require no installation of AuthZProof. Dependency acquisition is separate. CLI exit 0 means valid or matching inputs, 1 means a status mismatch, 2 means invalid or unsupported input; typed diagnostics name the error class. Tests cover compatibility, canonical ordering, reference restrictions, unsafe YAML, schema resources and CLI commands. Optional dependency tests must actually execute, not skip, for acceptance. Full OpenAPI validation and generalized schema resolution are not claimed.

## Local module evidence (2026-11-25)

Python 3.13.5, PyYAML 6.0.3, local Linux environment. The byte-identical modules and schema files were verified with `git hash-object`:

| File | Git blob |
| --- | --- |
| openapi.py | e7270c2e940f37fc8c1bb5c4c36f4784d37f2227 |
| input.py (inherited) | 1cc2822ae6cae75b067fa55ef6d7c9a0a8a533ad |
| contracts.py | 4c9718861712ed5ecde40319851d21fb214dae42 |
| policy-v1.json | 859e362514b0a507facc134ff18927d1eb465b88 |
| observations-v1.json | 7a628e721c8ee6ffdfa7e1877813a3f13d5e0bf0 |

Passed targeted checks: OpenAPI 3.0/3.1 registry, same-document pointer resolution, rejection of external and invalid pointers and cycles, YAML duplicate/anchor/tag/nonfinite/malformed/multi-document/deep inputs, deterministic order and URL-free provenance, Draft 2020-12 schema validation, conditional status restrictions, unknown-field/type rejection, canonical and idempotent v1 migration, unknown-version rejection. This is not a complete repository test run, installed wheel test or security audit. The separate CI contracts matrix requires PyYAML and jsonschema and runs the full check script. Hosted CI must execute successfully before acceptance.
