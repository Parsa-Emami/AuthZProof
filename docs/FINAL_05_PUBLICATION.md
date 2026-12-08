# AZP-FINAL-05 — Alpha publication preparation

Date: 2026-12-08. **NO-GO for publication.** Repository public, no release returned by GitHub. Main remains unprotected at ba6233986374e135552bd810297e390a788962bf. PR #11 draft/unmerged. No inferred owner approval, no new tag, release, upload, signing or administrative changes.

## Verified baseline

FINAL-04 `f20c22334da84e73bcb88364f16b35ef930d91c6`, tree `b070ad6d3bef67214990f08c538d64b350fe3931`: all six push and six PR workflows succeeded. Linux [48033398585](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48033398585), portability [48033398864](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48033398864): Python 3.11 and 3.13 on Linux, Windows, macOS each passed 335 extras tests without skips and 297 core tests with 38 optional skips. [Candidate build](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48033399236) repeated wheel/sdist bytes and installed/uninstalled the wheel; prior package 0.1.0, not an alpha release asset. New SHA requires fresh evidence.

## Implemented

Version 0.1.0a1 (PEP 440), target tag v0.1.0-alpha.1. Package, CLI --version, doctor and SARIF tool versions align; contract versions unchanged. Draft release notes and maintenance policy. Ten regression tests for version and preflight. Structural preflight checks current local fetched origin/main identity, preserved reviewed head and prior base ancestry and exact tree, alpha version, trusted digests of both evidence and bundle manifests, all fifteen alpha slots, exact three bundle members/checksums, exact-source wheel/sdist, metadata and generated core SBOM equality. No publication permissions or automated release workflow added; local preflight is intentionally read-only.

## Owner and independent reviewer closure

1. Enable and verify effective main protection/ruleset and confidential reporting; require independent review and all observed required checks. Complete independent source/security, all remotely visible history/surfaces, privacy/IP, current advisories and licenses/action provenance reviews. Verify anonymous clone from a signed-out environment.
2. Review the exact candidate, resolve every current CI failure, merge preserving history (no squash/rebase), fetch origin/main, verify exact merged tree and rerun all required checks. Record six independent platform/profile evidence slots for exact merged SHA, not prior candidate. Verify actual main protection and reviewer identities separately.
3. Build exact-main candidate in independently reviewed, hash-locked toolchain; validate official CycloneDX 1.6 schema, full dependency inventories, independently reproduced bytes/install and signed provenance. Sign the final manifest/artifacts with trusted signing identity; independently verify signatures and attestations. This phase does not implement or execute a signing service. Keep private audit evidence out of public logs/assets.
4. Obtain explicit owner signoff for exact SHA/tree, version, tag, artifact digests and publication. Complete the fifteen alpha slots using real evidence per ALPHA_RELEASE_GATE.md. Authenticate both manifest digests via a separate trusted review channel; do not self-compute and immediately trust them.
5. Run the following preflight in a trusted complete clone with freshly fetched origin/main, replacing every placeholder with reviewed values:

```sh
python scripts/publication_gate.py --commit MERGED_SHA --reviewed-head REVIEWED_SHA --prior-main PRE_MERGE_SHA --alpha-manifest private-audit/manifest.json --alpha-digest TRUSTED_ALPHA_SHA256 --bundle private-audit/candidate/bundle --bundle-manifest private-audit/candidate/bundle-manifest.json --bundle-digest TRUSTED_BUNDLE_SHA256 --sums private-audit/candidate/SHA256SUMS
```

Exit 0 means structurally ready for manual review only; 1 means incomplete evidence; 2 means invalid/inconsistent input. Always public_release_authorized=false. It does not fetch origin, verify real remote protection, signatures, official schema or actual reviews. A stale local origin/main ref can mislead; recheck remotely immediately before publication. No automation may interpret success as consent.

## Manual publication and post-release verification

Only after all gates and explicit approval: verify exact tag does not exist, create signed immutable tag pointing to reviewed merged main, verify signature and remote tag SHA, create GitHub prerelease draft, attach exact approved wheel/sdist/core SBOM, SHA256SUMS, reviewed public manifest and approved signature/provenance assets. Do not upload raw evidence, logs or private manifest. Complete draft release notes with actual reviewed evidence and public artifact identities; check draft before publishing. Verify public prerelease label, tag target, anonymous source access, asset hashes/signatures and installed CLI from independently downloaded assets on supported platforms. If a discrepancy is found, stop distribution, document issue and coordinate correction with owner; never silently overwrite immutable version or tag. Do not publish to PyPI without separately verified ownership and approval. GA remains separately gated.

No signing, official schema validator execution, independent audit, tag creation, asset upload or release publication is claimed. Prior successful CI is engineering evidence only.
