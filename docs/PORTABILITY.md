# AZP-14 — Portability and developer experience

## Support policy and actual evidence

Declared runtime floor: Python 3.11. Target test matrix: CPython 3.11 and 3.13 on Linux, Windows and macOS, core and extras. Additional supported-version decisions require actual tests. No claim of PyPy, every CPU architecture, or unsupported OS versions.

| Environment | Core full checkout | Extras full checkout | Installed wheel | Evidence |
| --- | --- | --- | --- | --- |
| Linux CPython 3.13.5 | pending | pending | pending final artifact | 106 focused reconstructed tests passed |
| Linux CPython 3.11 | pending | pending | pending | not run |
| Windows CPython 3.11/3.13 | pending | pending | pending | not run |
| macOS CPython 3.11/3.13 | pending | pending | pending | not run |

The eight new developer tests include actual child execution from a synthetic checkout with spaces and a non-ASCII path, exit propagation, environment normalization, invalid arguments and simulated interruption. The other 98 tests cover recent Mutation, Orchestration, Reporting, Dashboard, Performance and Supply Chain components. Linux Python 3.13.5: 106/106, zero skips, failures and errors; 29.006 seconds. The 22 local source/schema/test files matched Git blob identities. The full project CLI and earlier foundation modules were not all present in this reconstruction; no whole-project or final-SHA acceptance is inferred. The developer doctor reported Git available, PyYAML 6.0.3, jsonschema 4.26.0, packaging 25.0. This does not approve the older build toolchain.

## Portable launcher

`python scripts/dev.py doctor` reports local environment metadata, not package integrity. `cli`, `check`, and `acceptance` delegate to the existing entrypoints with the selected interpreter, cwd fixed to checkout root, UTF-8 output, user-site disabled, absolute source PYTHONPATH and removal of selected conflicting Python environment variables. No shell evaluation, installer, auto-fetch or external service. This is not isolation from a hostile checkout, interpreter, inherited environment or OS. Relative CLI paths are checkout-relative; use absolute paths otherwise. Normal subprocess exit codes propagate; interrupted wrapper returns 130. The process-tree cleanup is not independently certified.

## Independent acceptance matrix

For each OS/Python target, reviewer obtains a trusted complete clone, verifies exact full commit and tree, provisions clean separate core/extras environments from authenticated local wheelhouses for that Python and platform, and runs the source and exact-tree checks from [quickstart](QUICKSTART.md). Use supply_chain.py to verify each scope-specific lock; never reuse Linux native wheels as Windows or macOS locks. Core requires an empty dependency lock; yaml/test/build require their actual resolved closures and independently trusted hashes. No actual reviewed multi-platform lock files were generated without wheels and independent hash evidence.

For each run record OS, architecture, Python version, Git commit/tree, profile, command, exit code, actual tests/skips/errors/failures, and privately retain output. Full extras requires zero skips; review core-only skips individually. For primary acceptance, run every CLI command in its documented scope, including negative exit codes, nine schemas, JSON reports, four dashboard exports and benchmark smoke. Verify report encoding, quoted path arguments, non-ASCII directory, fresh installed wheel outside source, pip check and uninstall in disposable environment. Test loopback browser interaction and capability restrictions on real browsers; do not expose server. Verify final wheel/sdist and official SBOM; perform comprehensive current advisory, provenance, privacy/IP and independent security review. Run independently on Windows and macOS, not emulated output copied from Linux. Preserve actual evidence and submit exact merged-SHA reports to alpha gate; its structural check is not release approval. See [offline QA](OFFLINE_BUILD_AND_QA.md) and [supply chain](SUPPLY_CHAIN.md).

Actions remediation, exact complete clone, patched toolchain, final artifacts, actual cross-platform locks, full regression acceptance, independent reviews, protected main and public release remain NO-GO. No workflow changes.

AZP-15 follow-up: 117 focused Linux extras tests passed, 91 core passes/26 skips; the exact baseline tree manifest shows local reconstruction 22/145. Complete clone and independent platform acceptance still pending. See FINAL_ACCEPTANCE.md.

## FINAL-01C update (2026-12-08)

The integration baseline `82eb009a9a6e50f92dc56f1aa65870cf2702f733` passed hosted Linux 3.11 and 3.13 checks: 297 extras passes and 259 core passes with 38 skips per version. See [current evidence](FINAL_01C_RELEASE_READINESS.md). New Windows/macOS CI covers both versions and profiles with separate disposable environments; not yet executed on this revision. Hosted dependency resolution is not a vetted offline lock or independent artifact acceptance. Existing no-skips extras policy remains unchanged.
