# Q1 — Preliminary maintainer safety review

Status: PARTIAL / BLOCKED. This is a maintainer-side code review and regression hardening, not an independent third-party security assessment. Q0 remains blocked and AZP-05B must not enable real HTTP requests.

| Finding | Change | Evidence |
| --- | --- | --- |
| Q1-F01 | Re-read the CLI manifest before each simulated case and before success; deny if canonical content changes, disappears, or cannot be parsed. Direct Python callers may provide a loader; in-memory manifest mutation is also checked. | Seven new regression tests include revocation/drift and reload failure. |
| Q1-F02 | Pin stop-file parent directory identity during a single simulation; fail closed when replaced or unavailable, recheck identity after missing stop-file lookup. | Directory replacement regression; inherited stop, symlink and missing-parent tests. |
| Q1-F03 | Reject backwards wall-clock changes during review or simulation, including before first case. | Two clock reversal tests, inherited expiry checks. |
| Q0-F01 | Report discovered test count, errors, failures and skips; require no skipped tests in full-extras checks. Empty suites fail. | Four test-runner harness tests. |

Local evidence (Linux/Python 3.13.5): 26 focused test methods passed: 15 existing scope tests, 7 new scope review tests, 4 test-runner tests. The exact scope module, inherited input module, original scope test, new review test and runner files were used. Blob hashes: scope.py 50b4ef6c4b655c5a1e2792d4cf6ad1bd12b00b06; test_scope_review.py 2def2fd039c0dfd9f13adf64ab032702613abf1e; run_tests.py c890dbe55c6c55b7272a293b96aaca4d31e5bf5c; test_run_tests.py 73d3925d550d39285f87cda61bec6d4143a7fc45. Full CLI integration and full clean-clone suite not run. No independent review claimed.

## Residual trust boundaries

Reload is a local consistency check, not authenticated revocation or continuous monitoring. A local process may replace files between checks. Directory identity is a best-effort filesystem check, not an atomic guard; portability requires Windows/macOS testing. The manifest digest is not a signature and does not bind the stop-file path across separate invocations. The reviewed plan does not prove authorization. Output never grants execution permission. No transport, TLS, DNS, proxy, peer, real budget, retry or in-flight cancellation guarantees are provided. Real network execution stays disabled.

## Q1 exit checklist

- [ ] Q0 complete: full independent clean-clone run, green hosted checks, reviewed stack and protected main.
- [ ] Independent reviewer verifies parser, matrix, binding, manifest and scope logic against stated threat model.
- [ ] Verify failure tests across supported systems, resolve exploitable high/critical findings, record exact SHA and reviewed evidence.
- [ ] Only then design and independently assess a separately isolated synthetic lab transport with runtime safeguards. No live enablement based on this document or fixture results.
- [ ] Q2 history/IP/privacy/license audit and public alpha review can be prepared, but visibility remains unchanged until gates pass.
