# AZP-09 — Offline orchestration and evidence v1

Status: locally tested development candidate for the three synthetic domain engines (AZP-06/07/08). No HTTP requests, credentials, dynamic plugins, persistent mutations, external process execution by the engine, or release authorization. Earlier status/transport/matrix/scope commands remain separate; orchestration does not yet combine those contracts or infer permissions from OpenAPI.

## CLI and SDK

```sh
authzproof orchestration --lab fixed
authzproof orchestration --lab vulnerable
authzproof orchestration --manifest examples/orchestration.json
authzproof schema orchestration
```

The standalone module entrypoint is `python -m authzproof.orchestration` with the same orchestration arguments. Use an installed package or set PYTHONPATH=src. The manifest contains version "1", mode "synthetic", and jobs with exact fields id, engine, profile, fixture. Allowed engines: authn, semantic, mutation. Profiles fixed/vulnerable select built-in labs; authn supports fixed/custom only. Custom embeds the relevant existing synthetic fixture object; no file references, URLs or executable adapter names. Use synthetic identifiers only. Each engine receives its own fixture and retains its own contract validation; no data or authorization state flows between jobs. The job IDs must be unique. Run order is sorted by job ID; case order sorted by hashed case key. All three engines must be present, every job must have complete declared controls, and every case must pass for a passing aggregate. Any invalid input aborts the run rather than silently skipping a job. Bounds: twelve jobs, 1,500 aggregated cases, canonical JSON size at most 2 MiB; local CLI JSON reader also enforces its existing input size and nesting limits. Individual engine limits still apply.

Python SDK v1 is the module `authzproof.orchestration`: `lab_manifest(profile='fixed')`, `run(document)`, `verify_evidence(report)`, `compare(baseline, current)`. Each returns a JSON-compatible dict and raises InputError for invalid supported inputs. Use normal JSON-compatible fixture data, not arbitrary Python objects. Adapter dispatch is a closed allowlist for the three existing engines; normalization maps their results into case-level evidence. No public arbitrary third-party adapter registration or cross-version compatibility guarantee yet.

## Evidence and comparison

```sh
authzproof orchestration --lab fixed > baseline.json
authzproof orchestration --lab vulnerable > current.json
authzproof orchestration --verify-evidence baseline.json
authzproof orchestration --compare baseline.json current.json
```

Store files in a private ignored directory in real use. Exit 0 indicates passing aggregate or valid passing evidence/comparison; 1 means a failed assertion, incomplete controls, missing engine, or comparison scope change; 2 means invalid input/evidence. The vulnerable fixture intentionally returns 1. Valid evidence of a failing run also returns 1.

Job input SHA-256 is over canonical JSON (sorted object keys, compact separators, ASCII escaping, no NaN); list order inside a fixture remains significant. Run ID derives from SDK contract version and ordered job IDs/engines/input hashes. It is an input identity, not a timestamp, unique invocation identifier or engine-build provenance. Evidence SHA-256 covers the canonical report body without its own hash. The validator reconstructs summary, findings, run ID and digest from checked job/case records and rejects inconsistent metadata, duplicate case keys and unknown reason codes. Hashes detect inconsistent or accidentally modified evidence; an attacker can construct new coherent records and recompute hashes. No signature, trusted timestamp, repository SHA or independent verification of execution is implied. Preserve provenance separately, use trusted baselines, and never publish sensitive raw fixtures.

Reports omit raw tokens, resources, actor identifiers, field names/values, idempotency keys, case IDs and original fixture contents. Case keys hash the job ID, engine and case ID; finding IDs additionally hash the reason. Hashing is not anonymization for low-entropy identifiers. Job IDs remain visible. Only use invented identifiers and values. Findings are deduplicated within each job/case/reason (repeated failing mutation steps collapse; detailed original engine output is needed for step-level investigation). Expected authentication denials are passing controls, not findings. Authentication mismatch is normalized to decision_mismatch, without copying claims or raw diagnostic text. Coverage records aggregate cases and counts of jobs with complete declared controls; no endpoint or real security coverage metric.

Compare validates both reports before matching job/engine/case key. It returns added/removed cases, pass-to-fail regression candidates, fail-to-pass improvements, added/resolved finding IDs and changed job inputs. Scope changes (including added/removed cases) or changed inputs block a passing comparison, even if all current cases pass. A removed failed case must not be interpreted as remediation merely because its finding disappears; inspect removed cases and input changes. Changed inputs may represent changed expectations, observations or profile, not proven product regressions. This comparator is not independent security proof.

## Local acceptance

Exact inherited input, semantic, authn and mutation runtime blobs reconstructed and verified against the baseline Git tree. Sixteen new tests and seventeen inherited mutation engine tests ran on Linux/Python 3.13.5: 33 passed, zero failures/errors/skips. Standalone module CLI tests cover fixed/faulty, manifest, evidence verification, comparison and invalid duplicate-key JSON; manifest JSON Schema checked. Fixed suite: 36/36 across 3 engines. Fault-seeded suite: 28/36 passed, eight seeded fault cases failed, twenty deduplicated case/reason findings. Fixed-to-faulty comparison identifies eight candidates and two changed job inputs; reverse reports eight improvements, not independently verified remediation. These results are limited to the built-in synthetic corpus. Four new tested blobs verified against the staged tree. Primary CLI wiring, schema registration, smoke command and wheel membership checks added; full primary CLI and whole repository check not executed in this reconstruction. See release/AZP09_LOCAL_EVIDENCE.json.

No complete remote checkout, independent review, final artifact build, hosted CI, merge, public release or live execution. Actions remediation remains deferred. Next offline phase AZP-10: reporting and interchange formats with truthful severity and escaping.
