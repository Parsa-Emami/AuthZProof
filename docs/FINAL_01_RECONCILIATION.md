# AZP-FINAL-01 — Full Repository Audit, Stacked PR Reconciliation & CI Recovery

Date: 2026-12-01. Decision: integration candidate only; NO-GO for main, public visibility, tags and releases until acceptance is demonstrated.

## Baseline and reconciliation

- Main: `ba6233986374e135552bd810297e390a788962bf`; successful foundation and sensitive-file-guard push runs [45771776516](https://github.com/Parsa-Emami/AuthZProof/actions/runs/45771776516) and [45771776511](https://github.com/Parsa-Emami/AuthZProof/actions/runs/45771776511). Foundation Python 3.11 and 3.13 actually executed their test steps.
- Stack tip: `898e7668acc7fd5d37fdafd3e8d7a7d32697c2a3`; common ancestor `45c057101509d1d2bde3f1b098fbb7233cb6a261`. Compare API: diverged, 28 commits ahead and one behind; changed paths enumerated in the comparison. Recursive tip inventory: 152 regular tracked blobs, no truncation; no obvious credential/environment filename matches in the preliminary inventory. This is not a content or history secret audit.
- Preserve all stack-tip files and commit history, and retain the sole main-only change, the sensitive tracked file guard from P01-B. The integration commit has both main and stack tip as parents. No force push, deletion or main update.
- CI change: enable push checks on the integration branch alongside existing pull-request checks; emit a runner-start marker and verify checked-out SHA before the unchanged acceptance command. PR runs test GitHub's event merge SHA; push runs test the actual integration SHA. Both core and extras profiles remain mandatory; no continue-on-error or test suppression.

## PR disposition

| PR | Base | Head | Disposition |
| --- | --- | --- | --- |
| #4 | main | b3eadfeb | Included by ancestry; pending integration acceptance |
| #5 | azp-00-h-foundation-hardening | 1da04e5e | Included by ancestry; pending integration acceptance |
| #6 | azp-02-policy-openapi | 0273fddd | Included by ancestry; pending integration acceptance |
| #7 | azp-03-authorization-matrix | 722073e8 | Included by ancestry; pending integration acceptance |
| #8 | azp-04-safety-authorization-gate | 02c2f25d | Included by ancestry; pending integration acceptance |
| #9 | azp-05a-fixture-quality | f2d26ae9 | Included by ancestry; pending integration acceptance |
| #10 | q0-verified-acceptance | 898e7668 | Included by ancestry; pending integration acceptance |
| #1 | main | 09499dd4 | Separate setup-python v7 upgrade; defer until action provenance, compatibility and CI review |
| #2 | main | 03e4a8b9 | Separate checkout v7 upgrade; defer until action provenance, compatibility and CI review |

Keep original PRs open until the consolidated candidate passes and is merged; reconcile GitHub PR status after merge. Do not assume ancestry alone is a code review or acceptance result. Dependency upgrades affect the same workflow and are intentionally not combined with runner diagnosis.

## CI diagnosis

[Run 45610771021](https://github.com/Parsa-Emami/AuthZProof/actions/runs/45610771021) on the exact stack tip failed in all four jobs (139193373717, 139193374217, 139193374306, 139193374547). Each returned null steps; job 139193373717 log retrieval returned HTTP 404 BlobNotFound. No actual test failure is established. Prior main push executed successfully, so a global outage or a source defect cannot be inferred. Issue [#3](https://github.com/Parsa-Emami/AuthZProof/issues/3) remains open. No root cause claimed.

Main is reported unprotected; rulesets API returns 403 requiring GitHub Pro or public visibility. Do not change visibility as a workaround. Owner must establish effective protection before acceptance; document any approved transition separately.

Existing PR #10 reports 296 passing Linux Python 3.12 tests with extras; 258 passing and 38 optional skips on 3.13 core; reproducible wheel/sdist. Historical evidence only, not a rerun on this integration commit.

## Acceptance and next phase

- [ ] Confirm both parent SHAs and tree preservation after branch update.
- [ ] Verify integration push has four completed successful jobs with actual runner and acceptance steps, and guard succeeds on PR to main.
- [ ] Investigate account/runner permissions, billing or Actions service if steps remain null; retain run/job URLs and sanitized diagnostics.
- [ ] Review full source/diffs and dependency PRs, establish branch protection, verify exact-SHA acceptance and record evidence before merge.
- [ ] Merge only after required checks and review; verify main's exact new SHA and guard.
- [ ] Reconcile stack PRs and issue #3 only after evidence is available.

Next phase: AZP-FINAL-01A — Exact-SHA CI Acceptance & Protected Stack Merge. After acceptance, continue AZP-FINAL-02 — Remaining PR Disposition & Integrated Regression. All alpha/GA gates remain NO-GO; offline-only behavior preserved. No live transport or public release is added.
