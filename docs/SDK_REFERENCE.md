# Python SDK reference — provisional v1 contracts

The Python interfaces below are supported development candidates, not a stable compatibility promise. Core imports require no third-party runtime packages. Use a trusted installed wheel or source path and only invented fixtures. Validation errors generally inherit InputError; fixture transport has its own FixtureError. No arbitrary adapters or live API execution are exposed.

| Module | Public candidate functions | Result |
| --- | --- | --- |
| contracts | schema_document(kind), migrate_v1(document, kind, target="1") | Structural schema or canonical v1 contract |
| semantic | evaluate(document), lab(variant) | Synthetic resource/effect report |
| authn | evaluate(document), lab(), lab_fixture() | Synthetic authentication decisions |
| mutation | evaluate(document), lab(variant), lab_document() | Synthetic ordered state assertions |
| orchestration | lab_manifest(profile="fixed"), run(document), verify_evidence(report), compare(baseline, current) | Checked evidence or scope-aware diff |
| reporting | build_report(evidence, baseline=None), render(evidence, format="json", baseline=None) | Report model or (text, passed) |
| dashboard | create_server(evidence, baseline=None, port=0) | (server, private loopback URL) |
| performance | benchmark(profile="standard", iterations=5, budget=None, log_events=False), verify(report), compare(baseline, current, threshold_bps=2000), html_report(report) | Measured report, comparison or HTML |

```python
from authzproof.orchestration import lab_manifest, run, verify_evidence, compare
from authzproof.reporting import render

baseline = run(lab_manifest("fixed"))
current = run(lab_manifest("vulnerable"))
verify_evidence(baseline)
delta = compare(baseline, current)
output, passed = render(current, format="json", baseline=baseline)
assert not passed
assert not delta["same_inputs"]
```

Use documented v1 fixtures and respect each module's limits. A changed baseline profile is not proven regression; hashes detect structural inconsistency, not authenticity. Returned dictionaries are ordinary mutable Python objects; treat them as snapshots and verify before use. Do not use arbitrary objects, untrusted code, plugins or real secrets. For dashboard lifecycle close the HTTPServer when done; do not expose the capability URL. See each phase document for detailed contracts. Tests of recent standalone modules ran locally; full installed SDK compatibility and all target Python versions remain unverified.
