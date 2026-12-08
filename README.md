# AuthZProof

**Local-first authorization regression evidence for APIs.**

MIT-licensed source · Python 3.11+ · No required runtime dependencies · No cloud account or paid API.

> Alpha candidate (`0.1.0a1`), not a published release. The repository is publicly visible under MIT; no packaged alpha or stable release has been published. AuthZProof checks explicit offline contracts and synthetic fixtures, not live API security. The optional dashboard serves a read-only snapshot on IPv4 loopback; no outbound API scanning is implemented.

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

[AZP-15A integrated regression](docs/INTEGRATED_REGRESSION.md) records complete source-tree reconstruction, Linux core and extras checks, and local candidate packaging. [FINAL-01C](docs/FINAL_01C_RELEASE_READINESS.md) records successful hosted Linux Python 3.11/3.13 core and extras runs on the previous integration SHA and adds cross-platform CI. FINAL-04 hosted Linux/Windows/macOS checks and repeat builds passed on the prior development SHA. The alpha candidate requires fresh checks; protected main, independent final distribution and release acceptance remain pending. Public visibility does not imply release acceptance; the release decision is NO-GO.

Use only invented fixture data. Never share credentials, private API definitions, proprietary code or raw audit evidence in public reports. A passing test is not security certification.

See [AZP-15 final acceptance](docs/FINAL_ACCEPTANCE.md) for the historical checkpoint and release gates.

Current integration acceptance: [FINAL-02](docs/FINAL_02_INTEGRATED_ACCEPTANCE.md) records all seven prior development PR heads preserved in the integration branch and introduces a read-only history/tree gate. Main has not been merged or accepted; packaged release remains NO-GO.

Release security controls: [FINAL-03](docs/FINAL_03_SECURITY_AUDIT.md) describes count-only history CI, stricter sensitive-path checks, and private dependency advisory evidence comparison. These are not security certification or release authorization.

Release candidate engineering: [FINAL-04](docs/FINAL_04_RELEASE_ENGINEERING.md) provides exact-source repeat builds, package checks, isolated wheel installation and removal, checksum manifest and unsigned build evidence. No packaged release is authorized.

Alpha candidate: [release notes draft](docs/ALPHA_0_1_0_RELEASE_NOTES.md) · [publication readiness](docs/FINAL_05_PUBLICATION.md) · [maintenance policy](docs/MAINTENANCE.md). Version metadata is prepared; no release or tag is published. Source contracts and evidence schema versions are unchanged.
