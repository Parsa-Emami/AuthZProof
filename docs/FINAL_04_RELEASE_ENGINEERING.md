# AZP-FINAL-04 — Release engineering and provenance

Status: implementation candidate, no release approval. Baseline `15711fbad6f65c9dfac21862e55d6f7235c37fc0`. Linux, redacted history, tracked guard and integration push/PR workflows passed; cross-platform push [48031132572](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48031132572) and PR [48031143267](https://github.com/Parsa-Emami/AuthZProof/actions/runs/48031143267) failed. Windows archive-byte verification failed before tests; macOS integrated dashboard startup timed out. Disable automatic Git EOL conversion for archives, add count-only mismatch diagnostics, avoid HTTPServer reverse DNS for literal loopback and allow a bounded 45-second test startup. These are targeted remediations, not confirmed root causes or acceptance until rerun. Two tests added; no skips relaxed.

## Candidate build

In a trusted complete checkout, provision reviewed toolchain and dependencies per SUPPLY_CHAIN.md. Create private-audit and run:

```sh
python scripts/release_candidate.py --commit FULL_SHA --output private-audit/candidate
```

Reuses exact Git snapshot builder, two builds per distribution, normalized sdist, source membership and wheel RECORD checks. Validates filename, package metadata, version, Python requirement, MIT expression, extras and pure Python wheel tag. A disposable environment outside source installs the wheel with --no-index --no-deps, checks pip consistency, installed versions, console doctor, nine schemas, positive/negative orchestration, uninstall and removal of console entrypoint. Uses Python's bundled pip for this isolated smoke only; final independent installs require reviewed toolchains. No network sandbox is asserted.

Output contains bundle/ (wheel, sdist, core-sbom.json), bundle-manifest.json, SHA256SUMS and candidate-evidence.json. Build evidence records exact commit/tree, two build digests, observed toolchain, installed smoke and manifest hash. Core SBOM scope only; official schema validation and resolved dependency inventories are separate. Output is unsigned, not SLSA provenance or an attestation. Same-run checksum verification is consistency, not independent authenticity. No tag, signing key, publication credentials or release write permissions.

CI uses pinned checkout/setup-python and read-only permissions, online toolchain resolution for engineering feedback only. Build outputs remain on ephemeral runner; no artifacts uploaded or published. New workflow is required-check candidate. Eight candidate unit tests plus two portability tests. Current development package version stays 0.1.0; intended first published alpha is 0.1.0a1 / tag v0.1.0-alpha.1 after explicit acceptance. Version change must precede final artifact build; no existing 0.1.0 candidate is a public alpha artifact.

## Release closure

- Verify new exact-SHA CI across all platforms. Resolve all remaining failures without bypassing tests.
- Owner protection, independent audit, review and ancestry-preserving merge remain required. Rebuild on actual reviewed merged SHA with approved hash-locked wheelhouses; validate CycloneDX 1.6 using a trusted official validator, independently reproduce and verify bytes, and perform independent fresh installs on each target.
- Obtain trusted signing/attestation identity and independently verify signatures/digests. Keep private evidence and signoffs; verify advisory/license/privacy/IP gates and confidential reporting.
- FINAL-05 publication remains blocked until all fifteen alpha evidence slots, owner approval and exact version/tag/artifact binding are complete. GA is separate.

## FINAL-05 follow-up

All six push and six PR workflows passed on FINAL-04 commit f20c22334da84e73bcb88364f16b35ef930d91c6. All eight cross-platform push jobs passed, 335 extras tests with zero skips and 297 core tests with 38 optional skips per version/OS. The new alpha candidate version and publication preflight are documented in [FINAL-05](FINAL_05_PUBLICATION.md). This is historical baseline evidence, not current or merged-main authorization.
