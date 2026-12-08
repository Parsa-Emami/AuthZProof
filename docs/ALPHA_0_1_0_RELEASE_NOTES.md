# AuthZProof 0.1.0-alpha.1 — draft release notes

**UNPUBLISHED.** Python package version 0.1.0a1; intended tag v0.1.0-alpha.1. This is the first offline alpha candidate, not a production security certification.

## Highlights

- Spec-driven offline authorization status regression, OpenAPI/matrix/policy inputs and explicit recorded observations.
- Synthetic semantic, authentication and mutation fixtures; orchestration and baseline comparisons.
- JSON, SARIF, JUnit, HTML and evidence reports; optional IPv4 loopback read-only dashboard.
- No required third-party core runtime dependencies; optional restricted YAML and test dependencies.
- Source distribution, pure Python wheel, core CycloneDX SBOM and checksum manifest prepared by exact-commit release engineering.

## Compatibility and limits

Python 3.11+; CI specifically tests 3.11 and 3.13 on Linux, Windows and macOS. Only those versions/platform combinations with successful final evidence are supported for this release. No live API scanner, production credential handling, real BOLA/BFLA detection, JWT verification, external API or multi-user dashboard. Synthetic examples only. No GA or SLA. See SECURITY.md and docs/MAINTENANCE.md.

## Installation

Until publication, use source-mode instructions in QUICKSTART.md. After official release, acquire exact reviewed wheel and independently authenticated checksum from the official release, verify the digest and provenance, install in a dedicated environment with --no-index --no-deps and hash checking. Do not assume availability on PyPI. Final release assets, exact commit, verified signatures, SBOM validation and test evidence must be filled from actual acceptance; do not publish this draft as if those checks were complete.
