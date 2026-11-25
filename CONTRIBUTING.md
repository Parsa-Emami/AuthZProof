# Contributing

Contributions are welcome under the repository [MIT License](LICENSE). For larger changes, open an Issue describing the problem and expected test evidence first. Do not add code that scans third-party systems by default, bypasses authentication, exfiltrates credentials or attempts mass exploitation.

## Setup and checks

Requires Python 3.11+; no runtime packages are required for the current offline CLI.

```sh
PYTHONPATH=src python -m authzproof doctor
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m authzproof verify --spec examples/openapi.json --policy examples/policy.json --observations examples/observations-pass.json
```

Each PR should include tests, documentation, security impact, evidence of running the commands, and a note about license/provenance of imported material. Avoid personal or production data. No CI status should be represented as production security certification.

See docs/QUICKSTART.md for a clean environment and wheel smoke checks. Run `python scripts/check.py --require-extras` when test extras are installed; record actual skip counts, exact SHA and output. Review provenance and use only synthetic fixtures. History scans are private evidence, not a release approval.
