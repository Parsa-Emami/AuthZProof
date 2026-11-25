# AZP-02 — Local input contracts

Implementation candidate; acceptance awaits tests on the exact SHA, dependency review and the AZP-00-H infrastructure gates.

## Supported subset

OpenAPI 3.0.x/3.1.x JSON (stdlib only), or YAML via the optional MIT-compatible OSS PyYAML extra. The operation registry is not a full OpenAPI validator. Explicit unique safe operation IDs are required. Paths, operations and policy cases are deterministic by ID; human-authored IDs are retained, not inferred or replaced by hashes. No authorization permissions are inferred.

The parser validates same-document JSON Pointer references only. External/file/HTTP references, unresolved pointers, named anchors, operation references, path-item ref siblings and path-item cycles are rejected. Schema references can be recursive because their targets are checked but never expanded. This conservative input subset also rejects literal external $ref keys in examples; callers can remove unrelated example data locally. Limit: 2 MiB, depth 64, 200,000 structural nodes/events, 10,000 operations/references, 32 path reference hops. YAML rejects anchors, aliases, explicit tags, non-string/duplicate keys, multiple documents and non-JSON scalars. Use quoted numeric mapping keys such as response codes. YAML uses a restricted SafeLoader, not a full YAML 1.2 implementation.

`inspect` reports declared server provenance (document/path/operation or implicit), without raw server URLs. Empty server lists fall back to inherited declarations in this inspection model. This is metadata only, not URL safety validation or execution permission. AZP-04 must independently validate actual approved destinations.

## Versioned contracts

Bundled Draft 2020-12 policy and observation schemas describe v1. The runtime remains dependency-free for JSON and additionally enforces unique IDs, known operation/case references and actual integer HTTP statuses (no booleans or floating-point encodings). JSON Schema alone cannot express all these constraints. Unknown versions fail closed. Migration currently validates and canonicalizes v1 to v1; no invented v2 or lossy conversion. Introduce future versions with explicit migrations and compatibility tests.

```sh
python -m pip install -e '.[yaml]'
authzproof inspect --spec examples/openapi.yaml
authzproof schema policy
authzproof schema observations
authzproof migrate --spec examples/openapi.json --policy examples/policy.json
authzproof migrate --spec examples/openapi.json --policy examples/policy.json --observations examples/observations-pass.json
python -m pip install -e '.[test]'
python scripts/check.py
```

After installation, use requires no cloud or network; dependency acquisition is separate. CLI exit 0 means valid or matching inputs, 1 means a status mismatch, 2 means invalid or unsupported input; typed diagnostics name the error class. Tests cover compatibility, canonical ordering, reference restrictions, unsafe YAML, schema resources and CLI commands. Optional dependency tests must actually execute, not skip, for acceptance. Full OpenAPI validation and generalized schema resolution are not claimed.
