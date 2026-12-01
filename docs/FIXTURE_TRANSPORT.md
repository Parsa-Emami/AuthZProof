# AZP-05A — Offline synthetic transport contract

This candidate is deliberately not an HTTP client, network permit, target tester or transport security verification. AZP-04 acceptance and hosted CI are blocked. This step provides a deterministic status/fault fixture engine, not a bypass of scope controls.

The CLI validates an existing explicit v1 policy against the local OpenAPI registry, then compares independently declared fixture outcomes. A fixture row has exactly case_id, status, fault and delay_ms. For a status outcome, fault is null and status is an integer 100–599; for a fault, status is null and fault is timeout, connection_error or cancelled. Unknown/duplicate case IDs and additional fields (including headers, URLs and bodies) are rejected. Missing fixture cases are failures, never implicitly successful.

The maximum is 100 cases, 60,000 virtual milliseconds for each delay and for either configured limit. Results are sorted by case ID. A timeout consumes up to the timeout limit; budget exhaustion and cancellation stop subsequent cases. Boundary ties prioritize budget exhaustion; a completed outcome at its exact time limit is accepted unless the budget was already exhausted. No sleeping, retries, concurrency, real timeouts, transport or actual rate limiting are implemented. Results include only case ID, expected/observed status and bounded reason codes. The engine never accepts destination or credential inputs. Every report has network_requests=false and execution_authorized=false.

```sh
authzproof simulate --spec examples/openapi.json --policy examples/policy.json --fixture examples/transport-pass.json
authzproof simulate --spec examples/openapi.json --policy examples/policy.json --fixture examples/transport-fail.json
```

Exit 0 all matched; 1 synthetic mismatch or fault; 2 invalid input. No approval manifest required for offline fixture comparison, which cannot execute network requests. Future transport must not use fixture pass as authorization.

## Evidence and limits

11 focused unit tests executed successfully on Linux, Python 3.13.5, using the standalone module and test file. compileall passed. Git blobs: fixture_transport.py 1e1698767442347ffdf2c3b95e722715c9855fa3; test_fixture_transport.py 51cde4da76c4a0f8386c6e3d785cc871295cae2e. Includes no-network mocks, deterministic results, mismatch, missing, timeout, budget, cancellation, invalid values and connection failure. CLI integration checks are added to scripts/check.py but full clone/hosted suite not executed in this run. No transport/TLS/security claims.

AZP-05B remains blocked pending prior phase acceptance and isolated independent review of actual transport enforcement. Do not enable real I/O, TLS claims, peer verification, cancellation, concurrent budgets or cross-run replay prevention on the strength of this simulator.
