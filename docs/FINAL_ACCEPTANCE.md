# AZP-15 — Release engineering and final acceptance

**Decision: NO-GO for public alpha and GA.** Release acceptance is an evidence gate, not another feature-development completion claim. Baseline observed on 2026-11-25: commit `48bd3a7eb53d08244da49622ab9fa6b67f8bed97`, tree `ae5b67cd72d5d4035d1d1c2e933856726d0a6a0e`. Evidence below is baseline-scoped and does not establish acceptance of the commit adding this report.

## Verified baseline snapshot inventory

The authenticated GitHub connector returned a recursive tree with 145 regular file entries, not truncated. The new offline snapshot verifier reconstructed the canonical SHA-1 Git tree from all 145 path/mode/blob tuples and matched the independently observed root. The local reconstruction contains 22 matching baseline files, 123 missing, zero changed/extra/unsafe files. This is an actual incomplete-snapshot result, not a complete clone. The manifest is recorded in [AZP15_BASELINE_TREE.json](release/AZP15_BASELINE_TREE.json). It contains paths and Git object hashes, not source content.

Run the checker on a dedicated, trusted snapshot directory containing only exported source files (no .git, virtualenv, caches or generated outputs). Obtain the expected commit and tree identities independently via a trusted repository source. For the historical baseline:

```sh
python scripts/snapshot_verify.py --manifest docs/release/AZP15_BASELINE_TREE.json --directory PATH_TO_BASELINE_EXPORT --commit 48bd3a7eb53d08244da49622ab9fa6b67f8bed97 --tree ae5b67cd72d5d4035d1d1c2e933856726d0a6a0e
```

Version-1 manifest fields: version (integer 1), commit, tree, entries (list of exact path/mode/sha objects). Only regular Git file modes 100644 and 100755, lowercase SHA-1 IDs, bounded portable ASCII paths and unique case-insensitive path prefixes accepted. Duplicate/ambiguous paths, traversal, unsupported modes and inconsistent tree identities are rejected. The verifier computes Git tree object hashes and checks local regular file byte hashes, missing/extra/changed files and symlinks. Bounds: 5,000 expected entries, 2 MiB manifest, 32 MiB individual expected file and 64 MiB total read bytes; actual walk limited to 10,000 entries. Empty directories are not part of Git tree byte verification. No files are created or executed. Exit 0 complete byte snapshot; exit 1 incomplete/changed; exit 2 invalid input or infrastructure error. Output always public_release_authorized=false.

This is not a security sandbox, cryptographic provenance/signature checker, commit-object verifier, Git history check, checkout permission/mode validator or a substitute for a trusted full clone. Use a trusted static directory and exclusive access; hostile filesystem races, Windows reparse points/junctions and symlinked ancestors are not independently secured. SHA-1 Git object identity here is for matching the repository's object format, not a replacement for SHA-256 artifact integrity. Do not reconstruct a synthetic commit and label it the remote commit. Regenerate a manifest for any changed source tree; never reuse this historical manifest as final release evidence.

## Executed local regression evidence

Python 3.13.5, Linux, Git 2.47.3. Eleven new snapshot tests (including independent git write-tree comparison, duplicate/collision/path/mode rejection, hash drift, missing/extra files, symlink and exit-code behavior) passed. The focused local test reconstruction contains the 22 exact inherited files plus two new files.

| Profile | Tests discovered | Passed | Failed/errors | Skips |
| --- | ---: | ---: | ---: | ---: |
| Full extras | 117 | 117 | 0 | 0 |
| Core-only fresh venv (no pip or extras) | 117 | 91 | 0 | 26 |

Elapsed 30.196 seconds and 2.137 seconds respectively. These runs cover recent modules and launcher, supply-chain and snapshot tests; not the complete project, main CLI or exact final-SHA acceptance. Do not add historical test counts to these figures. Windows symlink tests may skip without suitable privileges; resolve and record that limitation rather than certifying a skipped test. Actual Windows/macOS and other Python versions remain untested.

## Preliminary current-source confidentiality screen

All 145 text blobs in the baseline tree were returned by GitHub without read failures and screened for four pattern groups: private key markers, GitHub/AWS credential tokens, JWT-like strings and credential-bearing URIs. No matches. This is a limited pattern check of returned current file text, not byte verification of the missing files or comprehensive scanning of secrets, IP, personal data or history. No assertion that secrets cannot exist. The new commit, all other refs, historical commit metadata/email fields, issues, comments, releases, attachments and Actions logs/artifacts require separate review. Previous non-noreply email metadata finding remains open for owner review. Do not publish raw audit evidence.

## Acceptance matrix and current disposition

| AZP-15 task | Disposition | Required closure |
| --- | --- | --- |
| 01 Full source | Blocked | Full trusted clone; verify exact commit/tree and all refs |
| 02 Regression | Partial | Complete core/extras checks and actual logs on exact commit |
| 03 Integrated CLI | Blocked | Run primary CLI, all documented positive/negative paths, local browser E2E and consumer imports |
| 04 Security audit | Partial | Full history and independent security review, remediate findings |
| 05 Dependency advisories | Blocked | Vetted patched toolchain, actual target locks and current comprehensive advisory/license review |
| 06 Final wheel/sdist | Blocked | Exact-source candidate build and fresh installs/uninstall |
| 07 Reproducibility | Blocked | Two independently reviewed builds from exact source; compare hashes |
| 08 SBOM | Blocked | Official CycloneDX validation and resolved scope inventories |
| 09 Signed provenance | Blocked | Independently trusted identity, signature/attestation and verification |
| 10 Privacy/IP | Partial | Owner and independent rights review, commit metadata and all surfaces |
| 11 Cross-platform QA | Partial | Actual Windows/macOS/Linux target Python versions, clean environments, artifacts |
| 12 Actions recovery | Deferred | Diagnose CI startup failure, restore and verify required checks when resumed |
| 13 PR/protection | Blocked | Review dependency PRs and stack, protect main, merge in reviewed order |
| 14 Go/No-Go | NO-GO | All fifteen alpha evidence slots and manual informed approval |
| 15 Public release | Blocked | Explicit owner approval after complete independent checks; GA separately requires G01–G14 |

The current local toolchain preflight was executed and blocked because pip 25.1.1 and setuptools 82.0.1 are below the AZP-13 floors. Do not weaken the floors or fetch unreviewed wheels to bypass this. No final wheel, sdist, official SBOM or signature was produced.

## Ordered completion runbook

1. Obtain a trusted full clone, including relevant refs, not a partial working-tree export. Verify the exact candidate SHA and tree. Review all history and public surfaces before visibility changes. Prepare actual platform-specific wheelhouses and independent digests per [SUPPLY_CHAIN.md](SUPPLY_CHAIN.md).
2. On each target run clean core and extras tests: `python scripts/dev.py check` and `python scripts/dev.py check --require-extras`. Run `python scripts/dev.py acceptance --commit FULL_SHA --require-extras` with separate environments and actual logs for alpha slots. Perform the core exact-SHA run without extras. Run documented CLI and independent platform/browser/consumer tests. Address any defects with reviewed commits, then rerun on the new SHA.
3. With approved patched tooling, build exact candidate artifacts using release_build.py, compare distributions using distribution_check.py, verify bundle with supply_chain.py, validate official SBOM and check real fresh installs. Independently review reproducibility and signed provenance. Keep all logs/digests in private-audit, not committed with secrets.
4. When Actions remediation is resumed, restore actual CI runs, review immutable action pins, dependencies and permissions, resolve Dependabot PRs #1/#2, and review stacked PRs #4 → #5 → #6 → #7 → #8 → #9. These are dependencies, not permission to auto-merge. Rebase/retarget and validate each step as necessary; do not skip required checks. Main currently remains unprotected at `45c0571`. Resolve protection/plan constraints and verify effective settings before acceptance.
5. Repeat all final source, artifact, advisory, cross-platform and required CI evidence on the actual merged SHA, using [ALPHA_RELEASE_GATE.md](ALPHA_RELEASE_GATE.md). Independent reviewer and owner signoffs remain manual. Only after all slots are valid and actual evidence is independently reviewed may the owner explicitly authorize publication. Public alpha scope must stay offline. Verify anonymous clone and effective rules only after an authorized visibility transition. No tag, release, merge or visibility change in AZP-15 checkpoint.

Machine-readable results: [AZP15_LOCAL_EVIDENCE.json](release/AZP15_LOCAL_EVIDENCE.json). The new source inventory check complements, but does not replace, the existing alpha gate. Do not mark any manual acceptance slot passed merely because of this report. Next work is closure of these P0 acceptance blockers; no new feature phase or AZP-16 maintenance release should conceal them.
