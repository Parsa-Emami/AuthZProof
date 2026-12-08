# AZP-FINAL-01B — Source review and protected main acceptance

Date: 2026-12-01. Status: partial implementation; main merge blocked. Tested baseline `30593222d192641b4d943e095533db5221cf27de`; new code changes require new CI evidence.

## Completed evidence

All four baseline workflows passed (10 jobs): [push CI](https://github.com/Parsa-Emami/AuthZProof/actions/runs/46614504782), [PR CI](https://github.com/Parsa-Emami/AuthZProof/actions/runs/46614513283), [push guard](https://github.com/Parsa-Emami/AuthZProof/actions/runs/46614504763), [PR guard](https://github.com/Parsa-Emami/AuthZProof/actions/runs/46614515021). Both extras push logs record 296 passing tests, zero skips/failures/errors. All eight CI jobs executed identity and isolated-environment acceptance steps. No extrapolation to the next commit.

All 145 changed-file patches from PR #11 were retrieved, and added/deleted line counts matched comparison statistics for every patch (12,551 additions, 144 deletions). Category coverage: runtime and schema 24, tests 30, scripts 12, docs/evidence 58, examples 9, other 12. Screened additions for private key/GitHub token/AWS ID patterns and risky execution/network/test-skip patterns. No matches to those three credential patterns. Subprocess/test-skip references, synthetic network-test references and YAML loader flagged for follow-up. YAML loader explicitly subclasses SafeLoader, rejects explicit tags, anchors and aliases, bounds depth/events, enforces unique string keys and JSON scalar types. Reviewed runner, acceptance, history pattern audit, dependency inventory, YAML loader and performance subprocess call sites; previous phase reviewed selected dashboard/scope/fixture boundaries. This is full diff coverage for the specified limited pattern screen, NOT exhaustive manual source, full history, independent security or secret scanning.

## Remediations

- 01B-DEF-01: unittest considers a mixed suite with expected failures successful by default. Reject any expected failures in both profiles, preserving optional skip behavior in core and no skips in extras. Add regression covering both modes.
- 01B-DEF-02: correct stale declared dependency inventory; add pip check to extras CI. Pin evidence and observed resolved versions documented separately; no claim of completed advisory/legal review.
- No active transport, public release or visibility change. All tests pending on the remediation SHA.

## Blocking conditions

Main remains `ba6233986374e135552bd810297e390a788962bf`, unprotected. Rulesets returns HTTP 403 (requires eligible plan or public repository); protection endpoint HTTP 403 (integration permissions). Available integration has no branch protection write action. Do not bypass protected merge. Owner action: enable eligible private-repo protection, then configure required checks, strict PR review, no force/delete, and verify effective enforcement. Do not publish private source to get a free ruleset. Dependency alerts endpoint is not exposed via connector; complete advisory, license and provenance assessment on trusted exact-SHA environment. Full manual source review still required. PR #1/#2 replacement validated on baseline, original PRs retained pending merge. PR #4–#10 preserved by ancestry; #11 remains draft. Issue #3 historical cause unconfirmed, current symptom absent; close only after integrated main checks pass.

Next: AZP-FINAL-01C — Protection Gate Closure & Final Main Acceptance. Exact-SHA CI and review evidence first; after enabled protection, merge #11 and rerun main tests, then reconcile prior PRs and issue. Release remains NO-GO.

## Superseding observation (2026-12-08)

The subsequent `82eb009a9a6e50f92dc56f1aa65870cf2702f733` candidate passed all four push/PR workflows (10 jobs); repository metadata now reports public visibility, rulesets list is empty and main remains unprotected. Historical private-plan observations above are retained as historical evidence, not current state. See [FINAL-01C](FINAL_01C_RELEASE_READINESS.md) for the updated owner action and release blockers.
