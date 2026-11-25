# AuthZProof

**Local-first authorization regression evidence for APIs.**

MIT-licensed source · Python 3.11+ · No required runtime dependencies · No cloud account or paid API.

> Pre-alpha development candidate. This repository is private; no public release is authorized. AuthZProof checks explicit offline contracts and synthetic fixtures, not live API security. The optional dashboard serves a read-only snapshot on IPv4 loopback; no outbound API scanning is implemented.

## Quick start

Use a trusted checkout and Python 3.11 or newer. These source-mode commands work without installing the project or fetching build dependencies. Run from the repository root with your chosen Python interpreter (on Windows, e.g. py -3.13 instead of python if needed).

```sh
python scripts/dev.py doctor
python scripts/dev.py cli --help
python scripts/dev.py cli verify --spec examples/openapi.json --policy examples/policy.json --observations examples/observations-pass.json
python scripts/dev.py cli orchestration --lab fixed
python scripts/dev.py cli dashboard --lab fixed
```

The dashboard prints a private local URL; stop with Ctrl+C. Do not expose that URL through a proxy, tunnel or port forwarding. The deliberately faulty synthetic suite returns exit 1, not an infrastructure failure. See [quickstart](docs/QUICKSTART.md), [CLI reference](docs/CLI_REFERENCE.md) and [portability](docs/PORTABILITY.md).

## Capabilities and limits

| Module | Implemented candidate | Important limitation |
| --- | --- | --- |
| OpenAPI and status contracts | JSON and optional restricted YAML, explicit matrix, recorded-status comparison | Not full OpenAPI validation or actual response inspection |
| Scope and transport | Reviewed dry-run plan, synthetic fixture time/fault simulation | No live execution permit or HTTP client |
| Semantic | Synthetic object, role and tenant resource/effect assertions | No real BOLA/BFLA detection |
| Authentication | Synthetic claim, expiry, issuer, audience, scope and revocation expectations | No JWT signature or live issuer verification |
| Property and replay | Isolated field/state and serial idempotency checks | No real mutations or concurrency guarantees |
| Orchestration | Three closed domain adapters, deterministic evidence, baseline comparison | Other earlier adapters remain separate; hashes are not signatures |
| Reports | JSON, locationless SARIF, JUnit, offline HTML and evidence | Severity unassessed; external consumer import pending |
| Local dashboard | Read-only loopback overview, findings, filters and exports | Not a production multi-user web application |
| Performance | Bounded synthetic latency/CPU/heap benchmarks | Not real API throughput or hard OS memory limits |
| Supply chain | Trusted lock/wheelhouse/RECORD and bundle byte verification | Actual vetted locks, signatures, comprehensive advisories and final artifacts pending |

## Example workflow

```sh
python scripts/dev.py cli orchestration --lab fixed
python scripts/dev.py cli orchestration --lab vulnerable
python scripts/dev.py cli benchmark --run standard --iterations 5
python scripts/dev.py check
```

Use the [reporting guide](docs/REPORTING.md) to save evidence and export reports with correct exit-code handling. Optional YAML/test packages must be acquired and verified separately; see [supply-chain guide](docs/SUPPLY_CHAIN.md). Install only an independently reviewed, hash-verified wheel in a dedicated environment. No default online installation is required.

## Documentation

- [Quickstart and installation/uninstallation](docs/QUICKSTART.md) · [Portability and platform acceptance](docs/PORTABILITY.md) · [Troubleshooting](docs/TROUBLESHOOTING.md)
- [CLI reference](docs/CLI_REFERENCE.md) · [Python SDK reference](docs/SDK_REFERENCE.md)
- [Architecture](docs/ARCHITECTURE.md) · [Portability ADR](docs/ADR-001-PORTABLE-OFFLINE.md) · [Threat model](docs/THREAT_MODEL.md)
- [Input contracts](docs/CONTRACTS.md) · [Matrix](docs/MATRIX.md) · [Scope gate](docs/SCOPE_GATE.md) · [Fixture transport](docs/FIXTURE_TRANSPORT.md)
- [Semantic](docs/SEMANTIC_FIXTURES.md) · [Authentication](docs/AUTHN_CONTRACTS.md) · [Mutation](docs/MUTATION_FIXTURES.md) · [Orchestration](docs/ORCHESTRATION.md)
- [Reporting](docs/REPORTING.md) · [Dashboard](docs/DASHBOARD.md) · [Performance](docs/PERFORMANCE.md) · [Supply chain](docs/SUPPLY_CHAIN.md)
- [Roadmap](ROADMAP.md) · [Implementation backlog](docs/IMPLEMENTATION_BACKLOG.md) · [Coverage matrix](docs/COVERAGE_MATRIX.md) · [Quality roadmap](docs/QUALITY_ROADMAP.md) · [Alpha gate](docs/ALPHA_RELEASE_GATE.md)
- [Open-source policy](docs/OPEN_SOURCE_POLICY.md) · [Public release plan](docs/PUBLIC_RELEASE_PLAN.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [License](LICENSE) · [Changelog](CHANGELOG.md)

## Verification status

AZP-14 focused reconstructed Linux/CPython 3.13.5 run: 106 tests passed, including eight new developer-launcher tests. This is not a complete Git checkout or full integrated acceptance. Windows/macOS, Python 3.11, final installed artifacts, real dependency locks, independent security/privacy/IP and official SBOM/consumer validation remain open. GitHub Actions remediation is deferred, PRs remain unmerged and release is NO-GO. Historical checkpoints are retained in the phase documents and changelog; do not combine test counts across checkpoints as a current passing suite.

Use only invented fixture data. Never share credentials, private API definitions, proprietary code or raw audit evidence in public reports. A passing test is not security certification.

## AZP-15 final acceptance checkpoint

[Final acceptance](docs/FINAL_ACCEPTANCE.md) is NO-GO. A 145-file remote baseline tree identity was reconstructed and checked; 22 local source/test files matched, 123 remain absent locally. 117 focused full-extras tests passed; core-only 91 passed and 26 optional skips. Current source text pattern screen found no matches in 145 baseline files, not a comprehensive audit. Full clone, exact merged-SHA regression and artifacts, patched toolchain, independent reviews and deferred Actions remain outstanding. No publication.
