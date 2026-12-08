# AZP-15A integrated regression

## Source reconstruction

The GitHub head of `q0-verified-acceptance` was `f2d26ae9eac42b0097d2c4c95c69fd348c9b521f`. All 150 files were retrieved at that commit and matched their Git blob IDs and byte sizes. The snapshot verifier found zero missing, changed, extra or unsafe paths. An independent `git write-tree` produced `2311b55a9676360b835330df1574e05ea989ea5d`, the tree recorded on the GitHub commit. Local archive checks used a temporary Git repository created from the verified file contents and modes. Full Git history and commit-object provenance remain unverified locally.

## Defects fixed

- The test runner accepted a suite made up entirely of skipped or expected-failure tests. It now requires at least one recorded success, preserves the explicit skip policy, and reports the success count independently of subtest failures.
- The strict acceptance and check commands omitted `packaging` from their dependency preflight. They now check all three declared test extras before running the suite.
- The shared regression suite now runs the matrix-to-policy pipeline through migration and recorded-status verification, compares all four report exports against the local dashboard, and round-trips a benchmark through verification, comparison and HTML rendering. It includes the expected failures for incomplete matrices and missing observations. The dashboard test talks only to the application started on IPv4 loopback.

## Local evidence

| Linux test profile | AZP-15 baseline | AZP-15A candidate |
| --- | ---: | ---: |
| CPython 3.12.14 with all extras | 291 passed | 296 passed |
| CPython 3.13.5 with a clean core-only venv | 253 passed, 38 optional skips | 258 passed, 38 optional skips |

Both profiles completed the archive and primary CLI smoke checks. The extras environment used PyYAML 6.0.3, jsonschema 4.26.0 and packaging 26.4. The build used pip 26.2.2 and setuptools 84.2.1. Two builds produced byte-identical wheels and normalized source archives, and the distribution verifier checked both archives against Git source membership. The wheel was installed from a local path in a disposable environment with package indexes disabled.

For a trusted Git checkout:

```sh
python scripts/dev.py acceptance --commit FULL_SHA
python scripts/dev.py acceptance --commit FULL_SHA --require-extras
python scripts/release_build.py --commit FULL_SHA --output NEW_LOCAL_ARTIFACT_DIRECTORY
```

## Release gates

The baseline [GitHub Actions run](https://github.com/Parsa-Emami/AuthZProof/actions/runs/45603844966) failed with four jobs and no recorded steps. A job log request returned 404. The runner failure still requires diagnosis. Python 3.11, Windows and macOS, browser rendering, external report consumers, and independent release evidence remain pending. The results qualify a local source candidate. The [public release gate](ALPHA_RELEASE_GATE.md) remains NO-GO.

## FINAL-02 follow-up (2026-12-08)

The later integration candidate passed hosted Linux Python 3.11/3.13 core/extras and guard; see [FINAL-02](FINAL_02_INTEGRATED_ACCEPTANCE.md) for exact SHA, actual job logs and history gate. Historical runner failure root cause remains unknown. Cross-platform and final main acceptance pending.
