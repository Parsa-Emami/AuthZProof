# AZP-08 — Offline property authorization and replay simulation

Status: implemented offline candidate with focused local evidence; full integrated acceptance pending. No real request, database, credential, executable payload, or external state change. The simulator is a toy model, not a real API authorization or concurrency test.

## Commands

```sh
authzproof mutation --lab fixed
authzproof mutation --lab vulnerable
authzproof mutation --fixture examples/mutation.json
authzproof schema mutation
```

Use a trusted editable installation or the existing source-mode instructions. Exit 0 means all expected observations match and each of PROPERTY, MASS_ASSIGNMENT and REPLAY has at least one declared success and rejection step. Exit 1 means a mismatch or missing declared control category; exit 2 means invalid input. The deliberately faulty lab should return 1. These categories are author labels, not proof of coverage of all properties or operations.

## Model

A fixture has version "1", mode "synthetic", mutation_consent (boolean) and cases. Every case defines a synthetic ID, category, initial map of invented numeric properties, actor read/write permission lists and a serial sequence of read/write steps. Each starts from its own fresh copy of initial state, revision/effect count zero and an empty idempotency cache. Mutating steps require explicit synthetic consent; it does not authorize real operations. Values are integers 0–1,000,000 only; arbitrary strings, actual credentials, arbitrary commands, live destinations and response bodies are not accepted.

Read returns the exact set of field names authorized by the actor's synthetic read policy (an empty set is allowed). Write checks the full set of requested fields against the actor's write allowlist and known field names before any change; a mixed permitted/denied or unknown-field write is rejected as a unit with status 403. This models atomic rejection, not database transactions or recovery. Authorized writes require the current revision unless replaying an identical accepted request. Idempotency keys are scoped to actor within the single case/resource. The request identity is the original revision plus the sorted field/value pairs. Identical accepted replays return 200 with no extra changes/effects, but report current state/revision rather than cached response data. Reusing the same actor key with different request identity or writing with a stale revision returns 409. Rejected writes do not consume a key. A successful no-op consumes its key but does not increment the revision/effect counter. Every state-changing accepted write increments both once. Permission sets are static, no time-based expiry/eviction, real parallel execution, locks, distributed race handling or actual rollback mechanism.

Each step explicitly declares expected status, visible fields, changed fields, complete post-state, revision and cumulative effect count. Mismatches are compared independently; a status match alone is insufficient. Every case is isolated and the original document is not mutated. All state is discarded after evaluation. Results include only synthetic case ID, category, ordinal, pass/fail, coverage counts and fixed reason codes; no actor IDs, key values, property names, property values or full post-state are emitted by the engine. Case IDs remain visible: the synthetic prefix is not a guarantee that user inputs are non-sensitive.

Bounds: 2 MiB JSON and depth 64 via existing loader; 100 cases, 100 steps per case, 1,000 steps total, 32 fields per state/payload, 16 actors per case. Runtime validation enforces exact fields, distinct case IDs, known actors, non-duplicate allowed field lists, strict integers (no booleans), full expected state key sets, expected status 200/403/409, read/write-specific fields and consent. The JSON Schema is structural; cross-reference, total-budget and consent checks remain runtime constraints.

## Built-in regression corpus

| Case | Fixed expectation | Seeded faulty variant |
| --- | --- | --- |
| Field access | Member sees public fields, admin sees both; unauthorized write rejected | Unauthorized field exposure |
| Mixed write | Reject all changes, allow subsequent permitted write | Unauthorized mass assignment |
| Unknown field | Reject unrecognized field, allow known field | No fault |
| Repeat | Identical replay has one cumulative effect, changed request with same key conflicts | Duplicate effect |
| Stale revision | Reject stale write, accept updated revision | Stale write accepted |
| Actor-scoped key | Independent actors may use same synthetic key | No fault |
| No-op | No state change/effect, identical replay stable, changed request conflicts | No fault |

Observed focused results: fixed 7/7 cases and 19/19 steps pass. Fault-seeded variant: 3/7 cases and 11/19 steps pass; 4/4 seeded fault cases identified (4 true positives, 3 true negatives, 0 false positives, 0 false negatives). These are hand-authored deterministic synthetic controls, not independently measured real-world detection accuracy. Fault injection is confined to the built-in synthetic lab; custom fixtures use the fixed model. Status matching alone misses the exposure and duplicate-effect replay steps. Actual BOPLA detection, independent adapter observations, external mutation/rollback consent and concurrency/race proofs are not implemented.

## Evidence

Linux Python 3.13.5, 17 focused engine/schema tests passed, compileall of those local files succeeded. The existing input.py was reconstructed and verified against its exact Git blob. The tested new engine/schema/test blobs are recorded in release/AZP08_LOCAL_EVIDENCE.json and matched the staged Git tree. CLI wiring, sample fixture, packaging completeness and three CLI regression methods are added; they require full checkout execution and are not claimed locally tested in this checkpoint. No full-suite result, final artifact build, independent review or hosted CI claimed. Actions remediation deferred; no workflow edit, merge or public release. AZP-05B live transport remains blocked.
