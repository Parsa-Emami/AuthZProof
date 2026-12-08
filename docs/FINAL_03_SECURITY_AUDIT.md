# AZP-FINAL-03 — Security, privacy, license and supply-chain audit

Date: 2026-12-08. **Implementation candidate; independent audit and packaged release NO-GO.** Main protection remains owner-deferred; no merge, tag, release or active transport.

## Actual baseline observations

Candidate `c167924c80fe2a127f5692b9b39c49eb683715a4`, tree `25445283e8357ff8cbd981da892522c4a76e05cf`. Linux push [48030128947](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48030128947), PR [48030147993](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48030147993), both history integration checks and both tracked guards succeeded. Both extras jobs ran 308 passes without skips; both core jobs ran 270 passes with 38 skips, zero failures/errors/expected failures/unexpected successes. Windows/macOS push and PR workflows remained queued. Actual installed extras versions are recorded in [dependency inventory](DEPENDENCY_INVENTORY.md).

Reviewed existing history scanner, dependency inventory and its tests, sensitive-file guard, pinned CI workflow definitions from preceding phases, declared dependency metadata, supply-chain floor checks, threat model and disclosure docs. Identified: tracked guard skipped vendor/node_modules, lacked private-audit and common key-extension detection; history scanner emitted finding identifiers by default, did not disable Git replace refs or reject non-commit-rooted refs; build inventory did not enforce the documented pip floor/packaging bounds. A full current-source connector batch exceeded the tool-call limit; no claim of complete blob review or full history audit from that attempt. Existing earlier pattern evidence is historical.

## Implemented controls

- Tracked path scanner: no directory exemptions, case-insensitive checks, audit directories, environment files, key suffixes, credential filenames, state files and runtime data paths; allow env examples for tracked checks only, flag historical examples for private review. Reuse existing guard check name.
- History: full local commit-rooted refs plus HEAD, no replace objects, reject replace refs/non-commit roots, aggregate author/committer/tagger non-noreply counts (not actual email values). Existing object/byte budgets retained. Public CI checks exact checkout SHA, reads full fetched history, emits aggregate counts and fails on pattern/path findings. No raw findings, object IDs or path digests published by summary mode. Private default detailed report contains identifiers, not matched values. Not a comprehensive secret detector, not remote ref enumeration; historical metadata requires human review.
- Dependency advisory comparison: bounded JSON with duplicate keys rejected, exact normalized name/version coverage, no skipped packages or fixing runs, no reported vulnerabilities, license metadata/files required; count-only output. No claim of database freshness or authentic audit origin.
- Build inventory uses existing pip and packaging constraints. No new runtime dependency. Six history/guard tests and eleven advisory tests added; actual new SHA CI pending.

## Private review runbook

Obtain a trusted full clone, fetch every relevant remote ref separately, verify commit/tree and audit configuration. In an ignored private-audit directory retain exact source identity, dated reports, reviewer and tool versions. Run:

```sh
python scripts/release_audit.py --summary-only
python scripts/release_audit.py > private-audit/history.json
python scripts/dependency_evidence.py > private-audit/inventory.json
python scripts/advisory_gate.py --inventory private-audit/inventory.json --audit private-audit/test-advisories.json --scope test
```

Use a reviewed current pip-audit version in a separate trusted environment. Obtain a no-fix JSON report for each exact resolved scope from a current advisory service using an exact-version requirements file containing the inventory components; do not silently ignore skips, use ignored vulnerability IDs or change versions during audit. The comparator accepts pip-audit-style dependencies rows (name, version, vulns or skip_reason), with no fixes. Repeat for yaml/build/core as applicable and record report SHA-256, collection time, source/database and actual tool exit codes privately. Empty core scope means no required third-party Python runtime packages, not a vulnerability-free product. Independently verify metadata/license-file hashes, license text, native/vendored components, action source and transitive dependencies, official SBOM and provenance; no scanner output is legal approval. Use reviewed isolated environments and vetted toolchains per SUPPLY_CHAIN.md.

## Remaining audit and release blockers

1. Actual new SHA history/guard and regression results; investigate all findings privately, rotate exposed credentials if any and coordinate history remediation with owner before destructive changes.
2. Independent full source, history and other remote surfaces (all refs, PRs/issues/comments, logs/assets), privacy/IP/rights review and current vulnerability database assessment. Commit/tag metadata counts are not PII clearance. No current live advisory lookup or legal signoff obtained in this session.
3. Actual independent full resolved license/build/CI/native inventories, reviewed locks, official SBOM schema and artifact provenance. No final wheel/sdist/SBOM produced in this phase.
4. Windows/macOS acceptance, effective main protection, exact merged-main CI and reviewer approval; verify private vulnerability reporting and confidential route.
5. FINAL-04 can develop artifact engineering while protection is deferred, but final candidate artifacts must be bound to reviewed merged main. FINAL-05 publication requires all fifteen alpha slots plus owner approval. No gate auto-passes from these scripts.

## FINAL-04 follow-up

Baseline push/PR security, Linux, history and guards passed. Both cross-platform workflows failed; [FINAL-04](FINAL_04_RELEASE_ENGINEERING.md) records observed failure categories and targeted remediations. No change to release blockers.
