# Public open-source distribution plan

Goal: make AuthZProof source, tests, documentation, schemas and build recipes freely available to everyone on GitHub under MIT; no account, paid API, commercial dependency or cloud runtime required for core use. Repository visibility was observed as public on 2026-12-08; the date and approval of the historical transition have not been established. No packaged release has been published. Public preview and stable GA are distinct decisions.

| ID | Phase | Deliverable and gate |
| --- | --- | --- |
| OSS-01 | AZP-13 | Audit all tracked files, full reachable Git history, branches, fixtures, release assets, logs and documentation for secrets, PII, employer/customer IP and third-party rights; rotate any exposed credentials and remediate history with explicit owner approval before exposure. |
| OSS-02 | AZP-13 | Verify SPDX/license and notices for code and transitive dependencies, including optional YAML/test extras, fonts and container images; produce SBOM and license inventory. |
| OSS-03 | AZP-14 | Reproducible clean-clone and wheel install on Linux/macOS/Windows; test core without optional deps, test full extras, no runtime network calls by default; public-readable installation and contribution docs. |
| OSS-04 | AZP-14 | Establish verified CI checks, least privilege, pinned reviewed actions, protection/rulesets, dependency updates, vulnerability reporting and secret scanning where available. Reassess free public-repo eligibility after preview conversion. |
| OSS-05 | AZP-14 | Prepare public preview: clear alpha label, README capabilities and non-claims, sanitized demo, SECURITY/CONTRIBUTING/CODE_OF_CONDUCT, issue templates, known limitations, public docs and owner approval for irreversible visibility effects. Preview requires privacy/rights audit and reproducible core tests, but is not a GA release. |
| OSS-06 | AZP-14/15 | After owner approval and audit, change GitHub visibility to Public, verify anonymous clone/read in a signed-out session, and verify effective branch controls. Never expose secrets or private work merely to unlock free CI. |
| OSS-07 | AZP-15 | Publish signed/checksummed tagged RC and release artifacts, then GA only after G01–G14 PASS. PyPI name/ownership and OCI distribution must be verified, not assumed; GitHub release archives remain a free alternative. |
| OSS-08 | AZP-16 | Publish support matrix, security response policy, release cadence, contributor process, maintenance and reproducible examples. Keep source available without mandatory commercial services. |

## Required evidence

For each gate record date, reviewer, exact commit SHA, commands, sanitized results and residual risks. Review all public claims against passing tests. No fake badges, certifications, download counts or coverage. No secrets, proprietary work or real customer API definitions in public history. No public visibility change or release is performed by AZP-02; this document is an execution plan. An early public alpha preview may precede v1 only when OSS-01/02/03/04/05 are satisfied and owner approves OSS-06. Stable release still requires all mandatory gates.

## Quality and early alpha checkpoint

See QUALITY_ROADMAP.md. Bring privacy/IP/history and license audit, independent clean-clone installation, CI remediation and public preview preparation forward after Q0. The owner intends public MIT distribution; the repository is already publicly visible. Independent anonymous clone verification and retrospective visibility/privacy/IP review remain required. A public alpha may be limited to working offline capabilities and must not advertise live testing. Stable GA remains subject to all release gates.

Q2 evidence and remaining NO-GO gates are recorded in Q2_PUBLIC_ALPHA.md. Use the redacted local history audit and actual core wheel SBOM after building a reviewed candidate, plus independent privacy/IP/license and full dependency review. Neither tool authorizes visibility change. Do not publish partial audit claims.

Q2-H checkpoint: see Q2_H_ACCEPTANCE.md. Local 113-test full-extras pass, core-only pass with expected optional skips, and actual repeatable core wheel with fresh Linux installation are recorded. Full clone, sdist, complete history/IP/privacy/license audit, SBOM official validation, hosted CI and owner acceptance remain outstanding. No public release.

Use ALPHA_RELEASE_GATE.md and scripts/alpha_gate.py for the fifteen private exact-SHA evidence slots; scripts/distribution_check.py binds selected artifact source files to the trusted Git commit. These are structural validators, never an approval or publication mechanism. No visibility change until owner and reviewers verify the evidence and repository controls.

Offline acceptance: see OFFLINE_ACCEPTANCE.md and release/LOCAL_DEPENDENCY_EVIDENCE.json. Local observed dependency/notice inventory and preliminary remote text screen only. Commit-email review, owner IP signoff, exact-SHA artifacts and independent acceptance remain required; Actions work deferred.

Offline build tooling and independent platform runbook: OFFLINE_BUILD_AND_QA.md. Local synthetic wheel/sdist reproducibility verified; baseline package Wheel install checked; final full-remote artifacts, current toolchain advisory clearance and official SBOM validation still pending. No publication.

AZP-15 current decision: NO-GO. See FINAL_ACCEPTANCE.md for verified baseline inventory, focused test results, build blocker, exact ordered acceptance and explicit owner approval gate. No visibility change, tag or release.

## FINAL-01C current release decision

See [FINAL_01C_RELEASE_READINESS.md](FINAL_01C_RELEASE_READINESS.md). OSS-06 visibility is observed, not accepted: document the historical transition and audit current public exposure immediately. No release, protection bypass or inferred owner signoff. The new platform CI jobs are engineering evidence, not a substitute for independent acceptance or reviewed dependency locks.

## FINAL-02 follow-up

Use [integrated acceptance](FINAL_02_INTEGRATED_ACCEPTANCE.md) and scripts/integration_gate.py to verify preserved stack history and exact merged tree. Structural pass does not approve merge or release. Owner-deferred protection remains a hard gate; independent audit may proceed on the candidate.

## FINAL-04 follow-up

[Release engineering](FINAL_04_RELEASE_ENGINEERING.md) generates a non-published candidate bundle. Independent signed provenance and final exact-main artifacts remain pending; do not publish development 0.1.0 outputs as alpha.

## FINAL-05 follow-up

Version 0.1.0a1 prepared, target tag v0.1.0-alpha.1, draft release notes and owner manual publication runbook available. See [FINAL-05](FINAL_05_PUBLICATION.md). No public package or tag created. PyPI publishing is out of scope until ownership and separate approval.
