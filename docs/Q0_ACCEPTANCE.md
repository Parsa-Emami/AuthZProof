# Q0 — Foundation and CI acceptance

Status: PARTIAL / BLOCKED. Baseline candidate 02c2f25dd8c49e7e9faa19401e5e0302cf7fa2fc. Main remains 45c057101509d1d2bde3f1b098fbb7233cb6a261. No public release, merge or live execution is authorized by this checkpoint.

| Work item | Evidence / exit criterion | State |
| --- | --- | --- |
| Q0-01 | Inspect latest runs, jobs and logs | Observed; root cause unknown |
| Q0-02 | Portable exact-SHA snapshot check and fail-closed report | Implemented; 7 focused tests passed |
| Q0-03 | Unify hosted jobs with the full local smoke/test command | Workflow edited, hosted execution pending |
| Q0-04 | Independently run full repository suite from clean clone, with and without extras | BLOCKED; private repo clone not available in local test environment |
| Q0-05 | Green hosted checks on candidate/merge SHA and inspect logs | BLOCKED, issue #3 |
| Q0-06 | Review and merge stacked PRs #4–#8 and Q0 sequentially; retarget descendants and revalidate | BLOCKED |
| Q0-07 | Resolve Dependabot PRs #1–#2 with reviewed action versions/pins and green checks | BLOCKED |
| Q0-08 | Effective required checks, no force push/deletion, controlled reviewer/admin recovery | BLOCKED, plan/permissions |
| Q0-09 | Record independently reproduced acceptance evidence before Q1/Q2 | Pending |

## Observed GitHub evidence (2026-11-25)

Latest AZP-05A run [45573994619](https://github.com/Parsa-Emami/AuthZProof/actions/runs/45573994619) completed failure. All four jobs report steps=null. Log requests for jobs 139067263781 and 139067264180 return 404 BlobNotFound. These observations do not establish billing, test failure or a specific runner failure as root cause. Earlier runs for AZP-04/03/02 and foundation also failed. Seven PRs open; #4–#8 stacked; #1/#2 dependency updates. Main protected=false; rulesets API returns 403 requiring GitHub Pro or public visibility. Administration and visibility write controls are not available through this connection. Do not purchase a plan, make private history public, bypass checks or retry indefinitely to hide the blocker.

## Reproducible local acceptance

On a reviewed, trusted checkout, with Git and Python 3.11+:

```sh
git clone https://github.com/Parsa-Emami/AuthZProof.git
cd AuthZProof
git checkout azp-05a-fixture-quality
git rev-parse HEAD
```

After the Q0 branch is available, check it out instead. Pass its full 40-character SHA (not a branch name) to `python scripts/acceptance.py --commit FULL_SHA`. For optional contracts, install the test extra in a dedicated virtual environment (`python -m pip install -e ".[test]"`) and add `--require-extras`. Acquisition of dependencies is separate from offline checking; use a vetted local wheelhouse if disconnected. For the JSON-only check use a fresh environment without extras. Save stdout as JSON if needed; stderr is the actual test output. Exit 0 means the committed check script returned success, 1 means a failed/timed-out check, 2 means snapshot/input/infrastructure error. The check is not a sandbox for untrusted code, independent attestation, installed-wheel test, dependency audit, proof of absence of network activity or release gate.

The tool archives the committed tree into a temporary directory, rejects symlinks and unsupported member types, limits archive/extracted size, and compares every extracted file's Git blob hash with the committed tree. It ignores uncommitted files and removes inherited PYTHONPATH/PYTHONHOME settings. Git SHA-1 here identifies existing Git objects, not a cryptographic trust/signing claim. File mode metadata is not reproduced; test code is executed with Python. Optional imports must succeed before the full script runs when required. The full script includes unit tests and positive/negative CLI smoke checks. Timeout is for the child process, not a process-tree sandbox. A passing report must be reviewed with test logs and skip counts. Hosted pull_request workflows check GitHub's actual merge SHA, not necessarily the PR head; record both and revalidate the exact merge result after retargeting. Head-SHA local evidence is separate.

## Local evidence for the new harness only

Executed seven unittest methods against temporary synthetic Git repositories on Linux/Python 3.13.5, all passed; compileall passed. Tests verify exact committed snapshot despite a dirty working tree, failed exit, timeout, malformed/missing SHA, export-ignore detection and unsafe archive member rejection. Exact local file blob hashes: scripts/acceptance.py d10a89c486df8341ec87fb51134b0ffee49a9abf; tests/test_acceptance.py 7a0e83bb360c026b8f517ecec6ba742dfc586dc1. The entire private AuthZProof repository was not cloned or executed in this environment. No full-suite pass, coverage score, CI fix or release readiness is claimed.

## Owner remediation and merge order

1. Inspect Actions run UI for runner allocation, Settings → Actions → General and account billing/usage; confirm root cause and remedy. Do not assume a subscription purchase is necessary.
2. Execute local checks with and without extras on the exact Q0 head, retain results and skip counts; separately validate each PR's merge SHA. Review security-sensitive changes and independently review safety gates.
3. Review #4 first; merge only with valid evidence, retarget #5 to main and repeat through #8 and Q0. Review #1/#2 individually; pin verified action SHAs and re-run checks. Do not force merge or rewrite shared history.
4. Verify actual branch rules and status contexts after enabling eligible controls. If private-plan limitations block controls, resolve before accepting contributions or document the owner-approved, audited public alpha transition and enforce protection immediately after.
5. Q0 is accepted only when full independent tests and hosted checks pass, dependency PRs are resolved, stack is merged, and effective repository controls are verified. Q1 and live transport remain blocked. Q2 public alpha requires its own history/IP/privacy/license review.

## Q0 follow-up

Run [45574932324](https://github.com/Parsa-Emami/AuthZProof/actions/runs/45574932324) on 4a7a3a4 also completed failure; all four jobs steps=null. Root cause unverified. The strict full-extras path now passes --require-extras to scripts/check.py and requires no skips in the test runner. The new runner emits actual counts and rejects an empty test suite. Four isolated runner tests passed; see Q1_SAFETY_REVIEW.md. This does not resolve the hosted runner failure or certify the entire suite. Q0 remains blocked.

## Q2-H local integration evidence

All baseline runtime/schema/test/script/example files were reconstructed and Git blob verified. Full 113-test suite revealed one incorrect matrix test; after correction both full-extras (113 passed, zero skips) and core-only (109 passed, four optional skips) scripts/check.py exit 0. See Q2_H_ACCEPTANCE.md and release/Q2_H_LOCAL_EVIDENCE.json. Full clean clone, hosted runner diagnosis, protection and merge acceptance remain pending.
