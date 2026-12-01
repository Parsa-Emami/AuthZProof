# AZP-FINAL-01A — Exact-SHA CI acceptance and protected stack merge

Date: 2026-12-01. Decision: candidate CI recovered; protected merge BLOCKED; public release NO-GO.

## Verified baseline

Candidate `0d95bfe57cfd6e3401485619a54edcd3992e82b1`, tree `e1220d013b341e7938c38c59a78738b5fafc3592`.

- [Push CI 46613953986](https://github.com/Parsa-Emami/AuthZProof/actions/runs/46613953986): four successful jobs with actual checkout identity and acceptance steps.
- [PR CI 46614021007](https://github.com/Parsa-Emami/AuthZProof/actions/runs/46614021007): four successful jobs.
- [Sensitive-file guard 46614020498](https://github.com/Parsa-Emami/AuthZProof/actions/runs/46614020498): successful.
- Retrieved the four push job logs and extracted the test-runner JSON: Python 3.11/3.13 core each 258 passed, 38 skipped; extras each 296 passed, no skips; zero failures/errors/expected failures/unexpected successes in all four. See release/FINAL_01A_BASELINE_CI.json. Evidence is for the baseline SHA, not the new revision.
- Issue #3: runner-start symptom absent on both successful candidate CI events; historical root cause unknown. Keep open until final protected main run verified.

## Focused review

Reviewed prior acceptance/archive and snapshot-verification code, test runner, developer launcher, bounded JSON parser, fixture transport and scope safety surfaces, dashboard loopback and security-header surfaces, packaging metadata, existing release gates, CI and both dependency patches. The local fixture engine does not authorize network execution; dashboard binds loopback. No claim of complete source, history, independent security or license review: 142 changed paths relative to main require full review. Scope, dashboard and transport review was targeted, not exhaustive. Current code remains pre-alpha, offline-only. No new runtime capability is added.

## Dependency PR disposition

PR #1 setup-python v7 and PR #2 checkout v7 each touch the old main workflow; their historical runs 45182253605 and 45182262378 failed. Do not merge old PRs independently. Verified official upstream v7 tag commit IDs and action.yml/README interfaces:
- [checkout v7](https://github.com/actions/checkout/tree/3d3c42e5aac5ba805825da76410c181273ba90b1): node24, safe fork defaults, supports ref and persist-credentials.
- [setup-python v7](https://github.com/actions/setup-python/tree/6d4fd22b20465ccc0f7354476588e8df7c9ca0e0): node24, explicit python-version remains supported.
Apply exact immutable SHA pins to candidate workflows, keep contents:read and disabled persisted checkout credentials, keep checkout identity assertion, add isolated virtualenv to each Linux CI job, and run sensitive-file guard on integration pushes as well as PRs. Upstream transitive dependency security review remains open. Do not close #1 or #2 before the replacement passes and is merged; no dependency PR is independently approved.

## Protected merge blocker

Main `ba6233986374e135552bd810297e390a788962bf` is unprotected; rulesets endpoint returns 403 with upgrade-to-GitHub-Pro-or-public message; branch protection endpoint returns 403 resource not accessible by integration. Do not use visibility change, force push, or manual bypass to resolve. Owner must enable eligible private-repository protection and authorize administration access, or complete independently reviewed public-transition gates before changing visibility. Configure required checks for both Python versions/core+extras and tracked-paths, pull request review, strict up-to-date checks, no force pushes/deletion, no bypass; verify effective settings via API. Keep PR #11 draft and #4–#10 open until acceptance and protected merge. No new main tests exist until merge; baseline main tests cannot stand in for integrated tests.

## Exit conditions

1. All new SHA push and PR checks green with actual steps and test summaries; no skip-policy relaxation.
2. Complete remaining full source and dependency review, resolve findings and document independently verified effective branch protection.
3. Merge #11 without losing ancestry; verify final main SHA and full main CI including guard.
4. Reconcile #1/#2 and #4–#10 after merge; close #3 only with exact main evidence and historical limitations.
5. Record final release evidence; no public visibility or release from this phase.

Next: AZP-FINAL-01B — Protection Enablement, Full Source Review & Main Acceptance. If blocked by repository plan, continue non-destructive review on candidate; no protected merge until conditions hold.
