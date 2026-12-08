# Open Source and Self-Hosting Contract

- AuthZProof's authored source code is MIT-licensed (see root `LICENSE`). The maintainer must inventory all future dependencies, fonts, fixtures, binaries and container base images before redistributing them. The MIT license does not relicense third-party assets.
- Runtime use of the JSON-only offline core needs only an OSI-compatible/free Python implementation; optional YAML uses open-source PyYAML (license audit required before public distribution) and does **not** depend on GitHub, internet access, proprietary APIs, credit cards, hosted telemetry, paid authentication or SaaS.
- GitHub Actions is a **convenience** for public CI; the exact CLI tests can be run locally without GitHub. No mandatory commercial build services or managed-cloud databases will be introduced for v1.0.0.
- Future live runner uses only documented opt-in local self-hosted deployment with synthetic data; optional integrations with commercial platforms may be added separately but never unlock core functionality.
- Any future UI, database or messaging feature must be self-hostable, use a license-compatible OSS stack, have build instructions and synthetic fixtures, and not demand cloud credentials. Avoid unnecessary services.
- Source archives, test code, API/schema definitions, build scripts and documentation must remain available to the public. Reproducibility, attestations and signing must be independently verifiable, with limitations documented.
- Supported versions, security reporting, CONTRIBUTING, changelog, release artifacts and license inventory are mandatory at GA. Contributors retain ownership while granting rights under MIT for merged contributions unless otherwise documented.
- Public distribution must not ship real credentials, exploitable target lists, private customer schemas or personal data. Even uploaded demo screenshots require rights and privacy checks.

See [PUBLIC_RELEASE_PLAN.md](PUBLIC_RELEASE_PLAN.md) for the staged public preview and GA checklist. Public visibility was observed on 2026-12-08; release authorization and independent privacy/IP review remain separate, outstanding decisions. See [FINAL-01C](FINAL_01C_RELEASE_READINESS.md).
