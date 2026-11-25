# CLI reference — v0.1 development candidate

Use `python scripts/dev.py cli COMMAND ...` from a trusted checkout or `authzproof COMMAND ...` after an independently verified install. Every command accepts --help. Commands below reflect the inspected main CLI at the AZP-14 baseline; full integrated CLI execution remains pending.

| Command | Required/representative arguments | Purpose |
| --- | --- | --- |
| doctor | none | Python runtime information |
| inspect | --spec examples/openapi.json | Local OpenAPI operation and server provenance |
| schema | policy / observations / matrix / scope / semantic / authn / mutation / orchestration / report | Bundled v1 structural schema |
| migrate | --spec FILE --policy FILE [--observations FILE] [--target-version 1] | Validate and canonicalize v1 |
| plan | --spec FILE --policy FILE [--format markdown or json] | Explicit case plan |
| verify | --spec FILE --policy FILE --observations FILE [--format json or sarif] | Compare recorded statuses |
| matrix | --spec FILE --matrix FILE [--format report or policy] [--allow-partial] [--require-complete] | Derive explicit expectations |
| scope | --spec FILE --matrix FILE [--manifest FILE --confirm HASH --stop-file FILE] | Review or simulate scope; no execution |
| simulate | --spec FILE --policy FILE --fixture FILE [--timeout-ms N] [--budget-ms N] | Offline virtual outcomes |
| semantic | --lab fixed or vulnerable / --fixture FILE | Synthetic resource and effects |
| authn | --lab / --fixture FILE | Synthetic authentication metadata |
| mutation | --lab fixed or vulnerable / --fixture FILE | Synthetic field/state/replay model |
| orchestration | --lab fixed or vulnerable / --manifest FILE / --verify-evidence FILE / --compare BASE CURRENT | Aggregate and compare verified evidence |
| report | --evidence FILE [--baseline FILE] [--format json/sarif/junit/html/evidence] | Render checked evidence |
| dashboard | --lab fixed or vulnerable / --evidence FILE [--baseline FILE] [--port N] | Local read-only server |
| benchmark | --run standard or large / --verify FILE / --compare BASE CURRENT / --html FILE | Synthetic local performance |

For benchmark options see [performance](PERFORMANCE.md). For scope confirmation and stop-file requirements see [scope gate](SCOPE_GATE.md). Report evidence format cannot use baseline. Authentication --lab is a flag, not a profile argument. Dashboard prints a capability URL and serves until stopped; it does not return a security verdict. Export files via stdout redirection using a fresh path; avoid saving invalid/empty output as evidence. Windows PowerShell 7+ writes UTF-8 with Set-Content -Encoding utf8NoBOM; older PowerShell redirection may create UTF-16/BOM output rejected by JSON loaders. Prefer the selected Python interpreter's subprocess capture with explicit UTF-8 if unsure.

| Exit | Interpretation |
| --- | --- |
| 0 | Command completed successfully within its own contract; scope does not authorize execution |
| 1 | Assertion, control, budget or comparison gate failed; expected for intentional faulty fixtures |
| 2 | Invalid input, arguments, unsupported environment or infrastructure error |
| 130 | Benchmark/launcher interrupted |

Not every command uses every code. Matrix report without --require-complete can succeed with unresolved expectations; inspect coverage fields. Dashboard normal shutdown is not a passing security test. JSON Schema alone cannot enforce all runtime constraints. Never interpret output as a real vulnerability score or release approval.
