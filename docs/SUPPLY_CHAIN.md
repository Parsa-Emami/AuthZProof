# AZP-13 — Offline supply-chain integrity controls

Status: implementation candidate, 23 focused local tests passed. No release approval. Core runtime requirements remain empty; packaging is an existing optional test/release tool. No automatic download, installation, external telemetry, signing or publication.

## Reviewed version floors (2026-11-25)

The prior review recorded pip 25.1.1 and setuptools 82.0.1. Rechecking upstream advisory information identifies pip CVE-2026-13346 fixed in [26.2.0](https://github.com/advisories/GHSA-qwm4-qh6w-59xr), setuptools CVE-2026-59890 fixed in [83.0.0](https://github.com/advisories/GHSA-h35f-9h28-mq5c), and the later Windows legacy installation issue [GHSA-xmj3-9gf7-h52w](https://github.com/advisories/GHSA-xmj3-9gf7-h52w) fixed in 84.1.0. Setuptools 84.1.0 declares Python >=3.10 on PyPI. The build-system floor is now setuptools>=84.1.0. The local candidate builder also rejects installed setuptools below 84.1.0 and pip below 26.2.0 (including prerelease/dev versions) before staging/building; packaging must be provisioned in the reviewed environment. This is a minimum for these specific findings, not a comprehensive CVE clearance or proof of installed package integrity. Actual local preflight on the old toolchain rejected it. No patched wheelhouse was supplied or installed; final build remains blocked. Earlier evidence is historical and not a current acceptance decision.

## Dependency lock and wheelhouse

A reviewer must select one target Python/platform and scope (core, yaml, test, build), obtain the complete dependency closure as vetted wheels, review their provenance, licenses and current advisories, and independently authenticate file hashes. Use a separate, read-only local wheelhouse directory containing exactly the selected files. A version-1 lock is JSON with exact fields version (integer 1), scope, project_sha256 (SHA-256 of exact pyproject.toml bytes), and packages (list of objects with filename and sha256). For core the list is empty. Other scopes must include every applicable dependency and no unrelated wheel. Build roots include declared build requirements plus security floors for pip/setuptools and existing optional packaging tool. The lock's own SHA-256 must be received from a trusted review channel, not calculated from an untrusted lock and immediately accepted as proof.

```sh
python scripts/supply_chain.py --project pyproject.toml --lock private-audit/test-lock.json --wheelhouse private-audit/test-wheels --sha256 TRUSTED_LOCK_SHA256
```

The verifier reads local regular files, rejects symlinks at file/directory inputs, duplicate JSON keys, mismatched project/lock/wheel hashes, unexpected directory entries, incompatible wheel filename tags/Requires-Python, metadata name/version mismatch, duplicate distributions, direct URLs and active extra requirements. It evaluates applicable PEP 508 markers with extra empty, checks all version constraints including cycles/repeated requirements, and rejects missing and unused distributions. It applies strict archive member checks (ASCII, no traversal, special files, encrypted members, casefold collisions), requires METADATA/WHEEL/RECORD and checks full RECORD file membership, SHA-256 and sizes. This intentionally strict subset does not accept every valid wheel, e.g. alternative RECORD hash algorithms, signed RECORD companions or some non-ASCII names. It does not fully validate wheel WHEEL tag metadata, native ABI, wheel installation semantics, package code, vendored graph or signatures. Bounds: 256 KiB lock/project/RECORD/metadata, 100 packages, 32 MiB per compressed wheel, 128 MiB aggregate compressed input, 128 MiB expanded per wheel and 10,000 members per wheel. Trusted directory and exclusive access required: no claim of race-free or hostile-filesystem safety. The tool does not execute wheel contents.

Success emits exact requirements lines (name==version --hash=sha256:digest) in JSON. Save only those lines to a new requirements file from the successful report. In a separate approved clean environment with updated reviewed pip, install using an OS-enforced offline environment and the same read-only verified wheelhouse. Recheck hashes immediately before installation:

```sh
python -m pip --isolated install --no-index --find-links /trusted/wheelhouse --only-binary=:all: --require-hashes --no-deps -r verified-requirements.txt
python -m pip check
```

Use an actual local path appropriate to the OS. This is a manual reviewed process, not performed by the verifier. For core there are no dependency lines; install the separately verified project wheel with no dependencies. See [pip secure installs](https://pip.pypa.io/en/stable/topics/secure-installs/). No universal lock is claimed; generate separate reviewed locks for each environment/scope. Do not silently fall back to an index or source distribution.

## Release bundle integrity

After a trusted complete clone and approved candidate build, run distribution_check.py against the exact commit to compare source membership and generate core SBOM. Independently validate CycloneDX schema, provenance, licenses and advisories. Create a private directory containing the one wheel, the one authzproof sdist, and core-sbom.json. Separately reviewed manifest JSON fields: version (integer 1), commit (40 lowercase hex), tree (40 lowercase hex), files (map from exact basename to trusted SHA-256). Receive the manifest digest and expected commit/tree from an independent trusted review.

```sh
python scripts/supply_chain.py --lock private-audit/bundle-manifest.json --bundle private-audit/bundle --sha256 TRUSTED_MANIFEST_SHA256 --commit FULL_COMMIT --tree FULL_TREE
```

This verifies expected identity fields, exact directory membership and artifact bytes only. It does not prove the wheel is AuthZProof or that the SBOM describes it; the existing distribution_check and independent official schema validation remain mandatory. No signature, SLSA level, attestation or authorization is inferred. A party controlling both the manifest and expected digest can supply arbitrary bytes. Store the digest independently, preserve source review, toolchain and reviewer identity separately. Success does not close any alpha gate automatically.

## CI and release controls

Reviewed existing ci.yml at baseline: global contents:read and checkout persist-credentials:false are good controls. actions/checkout@v4 and actions/setup-python@v5 use mutable version tags; optional test installation is not hash pinned. When Actions remediation resumes, review and pin upstream full commit SHAs, verify runner images, use target-specific reviewed hashed dependencies, minimal permissions, protected main and required checks, review Dependabot changes, and evaluate signed provenance with an independently trusted identity. Do not merge blindly or remove verification to work around billing. No workflow YAML or repository settings changed here. Existing history audit, dependency inventory, source/archive comparison, wheel core SBOM and alpha gate remain separate checks; they do not establish complete supply-chain clearance.

## Acceptance

23 focused Linux/Python 3.13.5 tests passed in 0.127 seconds, zero skips/errors/failures: synthetic wheel graph, marker/cycle/version checks, hash tampering, project drift, incompatible platform, unexpected files, unsafe member, identity mismatch, duplicate and unused packages, internal RECORD mismatch, trusted bundle identity/hash, and installed toolchain floors. Real environment with pip 25.1.1 and setuptools 82.0.1 rejected by new preflight. Exact tested module/test blobs verified against Git tree. New pyproject and release_build wiring require complete checkout acceptance. The fixtures are synthetic and are not approved production wheelhouses; no actual dependency installation, final wheel/sdist build, official SBOM schema validation, independent provenance/signature validation, full current vulnerability audit, full project suite or hosted checks were performed. See release/AZP13_LOCAL_EVIDENCE.json. Public release remains NO-GO.

Next phase: AZP-14 portability, documentation and complete acceptance, with priority on obtaining an exact full checkout, approved patched toolchains, real platform-specific locks, and independent reviews. Actions remains deferred at owner's request.

## FINAL-03 advisory evidence gate

The new read-only scripts/advisory_gate.py compares exact resolved inventory scope names and versions against an independently acquired pip-audit JSON report. It rejects missing, extra, duplicate, skipped or drifted components, nonempty fixes, reported vulnerabilities and missing license metadata/files. It cannot authenticate the audit origin, age, database coverage, license compatibility, SBOM or approval; a clean structural report is not clearance. See [FINAL-03](FINAL_03_SECURITY_AUDIT.md).
