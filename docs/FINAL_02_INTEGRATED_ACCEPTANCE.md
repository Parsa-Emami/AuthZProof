# AZP-FINAL-02 — Integrated main acceptance and OSS consolidation

Date: 2026-12-08. **Candidate implementation only; main acceptance and packaged release NO-GO.** Owner deferred branch-protection configuration; no direct push, merge, tag, publication, or approval is performed.

## Verified baseline

Candidate `6e99be43fbef7b51ba6e9f8bed4ba19f89c08900`, tree `a7930feff72ec62ee87aa0148e155c72ca2f7fff`, main `ba6233986374e135552bd810297e390a788962bf`. GitHub compare reports candidate 32 commits ahead of main, zero behind. For every PR #4–#10 the candidate is ahead and zero behind; the merge base equals its exact head SHA. The anchor set in scripts/integration_gate.py records those exact commits, main baseline and FINAL-01C. Ancestry does not prove unchanged content or independent review.

Linux push [48029155748](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48029155748) and PR [48029169259](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48029169259) succeeded; push guard [48029155711](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48029155711) and PR guard [48029169219](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48029169219) succeeded. Push extras jobs 147349386827/147349387296 each ran 299 passing tests with zero skips. Core jobs 147349387419/147349387356 each passed 261 with 38 skips. All four had zero failures, errors, expected failures or unexpected successes. Cross-platform push [48029155868](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48029155868) and PR [48029169283](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48029169283) were queued when checked. New revision requires fresh CI.

## Executable history gate

The dependency-free local tool validates exact commit identities in a complete trusted clone, checks all historical stack anchors, rejects a stale candidate base and optionally verifies merged commit ancestry and exact tree equality. It does not modify refs or contact GitHub. Exit 0 structural pass; 1 blockers; 2 unavailable or invalid input. The output always states release_authorized=false. It does not verify signature, review, branch rules, remote freshness, or CI by itself. Replace refs are disabled for its Git commands; trust the clone and its configuration.

Before merge fetch current refs in a trusted clone, record actual full base and reviewed head SHAs, then:

```sh
python scripts/integration_gate.py --candidate REVIEWED_HEAD_SHA --base CURRENT_MAIN_SHA
```

Use GitHub merge-commit strategy (not squash/rebase), preserving exact candidate history. If main advances, integrate it on the candidate, rerun CI and review. After protected merge, fetch main and verify the exact resulting commit:

```sh
python scripts/integration_gate.py --candidate REVIEWED_HEAD_SHA --base PRE_MERGE_MAIN_SHA --merged MERGED_MAIN_SHA
python scripts/dev.py acceptance --commit MERGED_MAIN_SHA
python scripts/dev.py acceptance --commit MERGED_MAIN_SHA --require-extras
```

The new read-only workflow verifies push history and, on PRs targeting main, the actual base/head and synthetic merge commit with full checkout history. The job name is integrated-history. Add it to required checks after observing it. Nine synthetic regression tests cover preservation, missing ancestry, base drift, real merge, tree drift, squash, symbolic/missing SHA and shallow history. New results remain pending.

## PR disposition and owner-deferred checks

- #11 remains draft pending effective protection, independent source review and complete candidate CI. Keep #4–#10 until merge and exact main checks, then verify actual GitHub state and close only redundant PRs with recorded ancestry evidence.
- #1/#2 are superseded candidates for action upgrades, not merged dependencies; verify exact action provenance and replacements on main before closing. Their original commits are not required ancestry.
- Issue #3 remains open; runner-start symptom recovered on Linux, historical root cause unknown. Close only after accepted main CI.
- No independent security, privacy/IP, dependency advisory or license approval inferred from green CI. Full source/history and package acceptance remain outstanding.
- Next non-mutating work can proceed as FINAL-03 (security/privacy/license/supply-chain audit) while protection is deferred. FINAL-02 main acceptance remains pending until exact merged-main evidence is available. FINAL-04 builds exact reviewed main artifacts; FINAL-05 publishes only after all alpha slots and informed approval.

## FINAL-03 follow-up

FINAL-02 push and PR Linux CI, tracked guard and integrated-history succeeded. Both Linux extras jobs ran 308 passing tests; core jobs ran 270 passes and 38 skips each. Windows/macOS still queued when observed. See [security audit](FINAL_03_SECURITY_AUDIT.md); main remains unprotected and unmerged.
