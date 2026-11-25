# AZP-06 — Offline semantic authorization fixtures

Status: implemented and locally tested development candidate. No HTTP execution, no authorization permit, and no security certification. AZP-05B, independent safety review and release acceptance remain blocked.

## Contract

The existing status-only verifier and observation contract are unchanged. This separate version 1 fixture evaluates explicitly declared synthetic resource IDs and simulated effect counts. It does not parse actual response bodies, request or accept credentials, issue requests, or change persistent state. It is not an API scanner. The built-in lab models object ownership, function authorization and tenant isolation in memory; the custom fixture evaluates expectations supplied by the author rather than deriving permissions from live systems or the OpenAPI matrix.

```sh
PYTHONPATH=src python -m authzproof semantic --lab fixed
PYTHONPATH=src python -m authzproof semantic --lab vulnerable
PYTHONPATH=src python -m authzproof semantic --fixture examples/semantic.json
PYTHONPATH=src python -m authzproof schema semantic
```

Use an editable install or set PYTHONPATH=src using the appropriate shell syntax on Windows. The example fixture returns six successful cases. Fixed lab returns exit 0; vulnerable lab deliberately returns exit 1. Exit 1 also means failed expectations or missing allow/deny control categories. Exit 2 means invalid input. Complete controls means that each of BOLA, BFLA and TENANT has at least one declared allow and one declared deny case; it does not measure endpoint coverage.

The document has version, mode (synthetic), cases and observations. Each case has id, kind, allowed, status, allowed_resources, required_resources and effect_count. Each observation has case_id, status, resource_ids and effect_count. Allowed resource IDs form an upper bound; required resource IDs form a lower bound and must be a subset. For denied cases, expected status must be 401/403/404 and both sets and effect count must be empty/zero. Allowed cases expect 2xx. Effects are explicit bounded synthetic counts, not actual side effects. Runtime checks strict integer types, unique case and observation IDs, known references, exact fields, valid IDs and relational constraints beyond JSON Schema. Inputs use the existing bounded JSON reader (2 MiB, duplicate keys rejected, max nesting depth 64), with at most 500 cases/observations and 100 resource IDs per list. Identifiers require a synthetic- prefix and a bounded ASCII pattern, but the prefix cannot guarantee that a user has not embedded real data. Use only invented case/resource identifiers. Raw resource IDs are not returned; case IDs and fixed diagnostic codes are returned. Report reason codes distinguish missing observations, mismatched statuses, unexpected resources, missing required resources and mismatched effect counts.

## Built-in lab and ground truth

Ten deterministic cases exercise an owner read, same-tenant peer denial, cross-tenant object denial, allowed admin function, denied member function, cross-tenant admin denial, two tenant lists, an empty tenant and cross-tenant list denial. The fixed implementation derives observations from in-memory actor roles, ownership and tenant rules. The deliberately faulty variant changes four observations. The declared expectations and seeded fault IDs are fixed independently of the evaluator.

| Seeded fault | Expected diagnostic | Status alone |
| --- | --- | --- |
| synthetic-peer | unexpected_resource | Would pass |
| synthetic-member | effect_count_mismatch | Would pass |
| synthetic-list-a | unexpected_resource | Would pass |
| synthetic-cross-list | status_mismatch | Would fail |

Fixed lab: 10/10 passed. Vulnerable lab: 6/10 passed, four seeded faults detected, four true positives, six true negatives, zero false positives and zero false negatives. Denominator: ten cases per variant. These are hand-authored fixtures, not an independent benchmark, real HTTP attack reproduction or measured general vulnerability-detection accuracy. No false-positive/negative metrics are inferred for custom fixtures. An actual adapter, authorized live testing, semantic extraction from real responses, replay/property assertions, independent corpus and independently reproduced coverage remain separate work.

## Acceptance evidence

On local reconstructed Linux/Python 3.13.5 inputs: 13 new tests passed; full-extras check 157/157 with zero skips, core-only 146 passed with 11 optional skips, both check commands exited 0. All seven changed runtime/schema/test/check/packaging blobs were compared with locally tested Git blob hashes. The custom six-case example also passed CLI and optional Draft202012Validator checks. The Wheel verifier now requires the semantic module and schema; final artifacts were not rebuilt in this phase. No clean full remote clone, independent review, hosted CI, merge, public release or live execution claimed. GitHub Actions remediation remains deferred. See release/AZP06_LOCAL_EVIDENCE.json.
