# AZP-FINAL-01C — Protection gate closure and OSS release readiness

Observed 2026-12-08. **NO-GO for packaged alpha and GA.** This phase implements portability CI and documentation reconciliation; it cannot enable repository administration controls via the available connector.

## Observed baseline

- Main: `ba6233986374e135552bd810297e390a788962bf`, unprotected.
- Integration baseline: `82eb009a9a6e50f92dc56f1aa65870cf2702f733`, tree `356fe62ab546c95508ff70495a049d2d824df261`. PR #11 remains draft; #4–#10 and dependency PRs #1/#2 remain open.
- Repository metadata reports public visibility; the rulesets list is empty and the release collection is empty. The historical transition date, approval and anonymous clone have not been independently verified.
- Four successful baseline workflows: [push CI](https://github.com/Parsa-Emami/AuthZProof/actions/runs/46615038933), [PR CI](https://github.com/Parsa-Emami/AuthZProof/actions/runs/46615047851), [push guard](https://github.com/Parsa-Emami/AuthZProof/actions/runs/46615038970), [PR guard](https://github.com/Parsa-Emami/AuthZProof/actions/runs/46615047819). All ten jobs completed with actual steps.
- Push job logs: Python 3.11 core (142529790783) and 3.13 core (142529790167) each report 259 passes, 38 skips; 3.11 extras (142529789624) and 3.13 extras (142529790745) each report 297 passes, zero skips. All four report zero failures, errors, expected failures and unexpected successes. These are baseline-only results.

## Changes and verification

Add eight Windows/macOS jobs (two versions, two profiles), fresh separate venvs, checkout SHA assertion, isolated core dependency check, pip consistency for extras, exact Git archive acceptance and unchanged strict extras skip policy. Pinned action SHAs match the previously successful Linux workflow. Normalize Python environment case and encoding for child checks; add environment and non-ASCII path tests. Existing Linux workflow and sensitive path guard remain intact. New tests and workflow outcomes are pending; platform-specific skips must be resolved, not concealed. Hosted extras are resolved online and are not approved offline locks.

## Required owner action

In GitHub Settings > Rules > Rulesets, create an active branch ruleset for main (or use Branches protection). Require pull requests and independent review, dismiss stale approvals, require current successful status checks for Linux, all portability jobs and tracked-paths, require up-to-date branches, block force pushes and deletion, and avoid bypass actors. Configure exact check names after the new jobs are observed. Verify effective enforcement, not merely the UI configuration. A sole maintainer must arrange an independent reviewer rather than pretend a self-review occurred. No direct main write or merge until protection and review are confirmed.

## Release sequence

1. Review the new exact-SHA CI runs, all prior source changes and dependency action provenance. Resolve failures and record actual evidence.
2. Audit current public exposure and full reachable history/refs, personal data, rights, secrets, issues, attachments and artifacts; rotate any exposed credentials and review remediation with the owner. Public visibility is not proof of completed audit.
3. Establish and verify effective main protection. Review and merge PR #11 without losing ancestry; rerun exact merged-main CI and reconcile superseded PRs and issue #3 only after verified evidence.
4. Complete independent cross-platform clean installs, reviewed dependencies/locks and advisory/license review. Produce exact-main wheel/sdist, checksums, reproducibility, validated SBOM and independently verified signed provenance. Verify anonymous clone and confidential vulnerability reporting.
5. Complete all fifteen alpha gate evidence slots privately and obtain explicit informed owner approval for the exact version; use a pre-release label and document offline-only scope. GA requires its separate gates. PyPI publication is optional and requires verified package ownership.

No visibility change, tag, release, active transport, or automatic approval is performed. Current SHA acceptance and independent review are pending. Historical records remain historical.

## FINAL-02 follow-up

[Integrated acceptance](FINAL_02_INTEGRATED_ACCEPTANCE.md) records subsequent Linux core/extras and guard success on FINAL-01C, 299 extras passes per version, and deferred owner protection. Cross-platform acceptance is pending; no protected merge or release.
