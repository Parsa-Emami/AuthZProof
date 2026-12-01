# AZP-00-H — Foundation hardening

Status: implementation proposed; acceptance BLOCKED until hosted CI and protection evidence exist. Baseline SHA: `45c057101509d1d2bde3f1b098fbb7233cb6a261`. No release or public visibility change is authorized by this work.

| Task | Acceptance | State |
| --- | --- | --- |
| H-01 | Strict bounded UTF-8 JSON, depth 64, duplicate keys/non-finite numbers rejected; malformed input has exit 2 | Input module locally checked; full CLI execution pending |
| H-02 | Exact policy/actor/observation fields, controlled invalid-type errors; existing fixture compatibility | Implemented; execution pending |
| H-03 | Portable offline check script and PR evidence template | Implemented; execution pending |
| H-04 | Reconcile repository visibility, track all remaining tasks and release criteria | Implemented |
| H-05 | Diagnose runner/account failure and obtain green CI on exact candidate SHA | BLOCKED, issue #3 |
| H-06 | Enforce main branch PR/checks/no force pushes/no deletion | BLOCKED, repository settings/plan |
| H-07 | Review Dependabot PRs #1 and #2, verify compatibility and green CI before merge | BLOCKED by H-05 |

## Observed infrastructure evidence (2026-11-25)
- Main run [45182112358](https://github.com/Parsa-Emami/AuthZProof/actions/runs/45182112358) attempt 2 failed. Both matrix jobs report null steps; this is not a test failure diagnosis.
- [Issue #3](https://github.com/Parsa-Emami/AuthZProof/issues/3) remains open. Actions permissions endpoint unavailable through connection. Account billing and runner entitlement remain unverified.
- Main branch reports protected=false and zero required checks. Protection endpoint returns 403 (resource not accessible by integration). Rulesets endpoint returns 403 (upgrade to GitHub Pro or make repository public). Do not change visibility or purchase a plan without owner decision.
- PR #1 setup-python v5→v7 and PR #2 checkout v4→v7 are unmerged; both previous CI runs failed. Do not bypass validation.

## Owner-side remediation
1. Review repository Settings → Actions → General and account Billing/usage; inspect run UI and runner allocation diagnostics. Confirm actual root cause before editing workflow or retrying.
2. Run `python scripts/check.py` on clean clone, Python 3.11+; no network/paid API required. Re-run hosted checks on candidate SHA and preserve job logs and URL.
3. Once eligible, require PRs and the two actual check contexts from a successful run, require up-to-date branches, dismiss stale approvals where practical, forbid force push/deletion and avoid admin bypass. Verify effective enforcement with a disposable branch/PR; never lock out the only maintainer without a review/recovery plan.
4. Review Dependabot release notes and diffs independently, retest against updated base, pin vetted action commit SHAs and merge only with green checks.
5. Record evidence in this document or release evidence file with UTC date, SHA, OS/Python, command/result and reviewer; do not mark H-05/H-06/H-07 complete until proven.

## Local module evidence (2026-11-25)
The initial input-module check on Python 3.13.5 exposed that deeply nested JSON could be accepted by the parser. Explicit depth limit and finite-float validation were added. The corrected module was tested locally (17 assertions covering valid data, malformed inputs, duplicate members, non-finite values, depth, size and exact fields). Tested Git blob: `1cc2822ae6cae75b067fa55ef6d7c9a0a8a533ad`. This is module-only evidence; full integration/CLI tests and hosted checks are not certified.

## Known boundaries
No live HTTP client, credential processing, security certification or verified isolation. Strict fields intentionally reject unrecognized policy/observation metadata; versioned schema migration belongs in AZP-02. Input size is bounded; comprehensive parser fuzzing and schema validation remain pending.

## Q0 update

See [Q0_ACCEPTANCE.md](Q0_ACCEPTANCE.md) for current failure evidence, exact-SHA snapshot checks and sequential PR acceptance. H-05–H-07 remain blocked; workflow refactoring is not a diagnosis or proof of restored runner allocation.
