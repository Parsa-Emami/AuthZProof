# AZP-10 — Advanced offline reporting v1

Status: development candidate, focused tests passed; primary CLI/full-checkout and external consumer acceptance remain pending. The reporting engine renders existing synthetic orchestration v1 evidence, not live scanner output. No network, real vulnerability assessment, credential handling or automatic publication.

## Commands and SDK

Generate evidence in a trusted private directory. Use the installed CLI or set PYTHONPATH=src for source execution. The deliberately faulty profile returns 1, which is expected.

```sh
authzproof orchestration --lab fixed > baseline.json
authzproof orchestration --lab vulnerable > current.json
authzproof report --evidence current.json --baseline baseline.json --format json > report.json
authzproof report --evidence current.json --baseline baseline.json --format sarif > report.sarif
authzproof report --evidence current.json --baseline baseline.json --format junit > report.xml
authzproof report --evidence current.json --baseline baseline.json --format html > report.html
authzproof report --evidence current.json --format evidence > verified-evidence.json
authzproof schema report
```

The standalone module command `python -m authzproof.reporting` accepts the same report arguments. SDK: `from authzproof.reporting import build_report, render`; `build_report(evidence, baseline=None)` returns the JSON-compatible model; `render(evidence, format='json', baseline=None)` returns (text, passed). Use only the supported verified evidence objects. Exit 0: passing report; 1: assertion or blocking gate failure (report still produced); 2: invalid input/evidence. Shell redirection can truncate a pre-existing output file before execution; use new paths. The CLI writes to stdout only; no arbitrary file creation by the renderer. Format evidence cannot be combined with a baseline.

## Formats and interpretation

- JSON: versioned model, executive totals, hashed job/case references, findings, blocking gates and optional comparison counts. Validate its structure with the bundled report-v1 Draft 2020-12 JSON Schema and optional jsonschema test extra. Cross-field totals and integrity are derived from checked source evidence, not established by schema validation alone.
- SARIF 2.1.0: deterministic rule IDs, result levels and partial fingerprints, source evidence hash in run properties. Results have no source-code locations because no code location was observed. This is locationless synthetic assertion evidence, not a SAST report. Formal SARIF schema conformance and individual platform import have not been verified.
- JUnit XML: one testcase for each synthetic case plus one testcase per blocking gate; failure counts include both. Generated with ElementTree, parsed locally and counts reconciled. JUnit is a family of consumer formats, not a universal schema. No invented timings, stack traces or execution provenance. Consumer import remains untested.
- HTML: self-contained responsive report with native expandable job sections, executive totals, finding list and comparison. Escaped dynamic content, restrictive CSP, no JavaScript, external assets, links, or remote requests. Native interactions require no scripting. Markup protections tested, not independent browser/XSS certification.
- Evidence: canonical JSON serialization of validated orchestration evidence with its original logical contents and digest. This is not a signed archive or anonymized public artifact; original synthetic job IDs remain visible.

A finding is a failed case/reason assertion, not a unique real vulnerability. SARIF error denotes an assertion/gate failure, not High/Critical vulnerability severity. All findings carry vulnerability_severity=unassessed. OWASP API Security Top 10 (2023) tags are broad review context: authn relates to API2; semantic resource/status/effect assertions may relate to API1 or API5; mutation property/state assertions may relate to API3. The normalized evidence lacks exact per-case vulnerability category and real impact; contextual tags do not establish coverage or confirmed classification. Replay revision and other ambiguous assertions may remain unmapped. No CVSS score or exploitability claim.

Missing domain engines, incomplete positive/negative controls and baseline scope changes are explicit blocking gates, even when all actual assertions pass. A report with baseline includes both evidence hashes and counts of changed inputs, added/removed cases, candidate regressions/improvements and new/resolved findings. Changed inputs require review; scope drift cannot pass. Review the detailed orchestration comparison for specific changed cases. A removed failed case is not proof of remediation.

## Data protection

All source evidence is verified by orchestration.verify_evidence before generating any format. Only checked reason codes, engine names, counts and hashes flow into ordinary reports. Job IDs are additionally hashed; hashes of low-entropy synthetic IDs are not anonymization. Evidence format deliberately preserves original job IDs. No raw fixtures, token claims, resource data, actor keys or real secrets belong in evidence. Do not publish private input or output without review. Input limit is 2 MiB through the existing reader and orchestration checks; output limit is 8 MiB after serialization. Structural digests detect inconsistent changes, not forged coherent evidence, authenticity or proof of execution.

## CI interoperability — prepared, not deployed

Use local commands first. For a future trusted CI job, generate JSON and JUnit artifacts; retain the report even when exit 1, but propagate a nonzero final job status. Exit 2 is an invalid evidence/infrastructure failure and should not be treated as a valid report. On POSIX shells, explicitly capture the status rather than discarding it with || true.

```sh
status=0
authzproof report --evidence current.json --format junit > report.xml || status=$?
case "$status" in 0|1) ;; *) exit "$status" ;; esac
exit "$status"
```

Configure artifact publication in a separately reviewed CI job:

| Platform | Future integration | Caveat |
| --- | --- | --- |
| GitHub Actions | Upload JSON/HTML/XML as private workflow artifacts on success/failure | Code scanning SARIF import requires a supported configuration and may reject locationless results; no fake source locations or automatic upload |
| GitLab CI | Set artifacts:reports:junit to report.xml and preserve the job status | Generic SARIF is not a GitLab security report schema; verify consumer behavior |
| Jenkins | Publish report.xml with the JUnit plugin in a post/always step | Preserve the build failure; verify plugin and artifact permissions |

These instructions do not change workflow YAML, install plugins, initiate hosted runs, require paid services, or send evidence anywhere. Platform import testing and independent verification remain outstanding.

## Local acceptance

Linux Python 3.13.5: 51 focused/inherited tests passed (18 new reporting, 33 prior mutation/orchestration), zero failures/errors/skips. Compileall passed; standalone CLI exercised all five formats with fixed/faulty input, comparison and invalid JSON; core HTML smoke with python -S returned 0. Bundled report schema checked and generated JSON validated with jsonschema 4.26.0. Fixed suite 36/36; faulty with fixed baseline: 28 pass, 8 fail, 20 distinct assertion findings, one scope gate; SARIF 21 results, JUnit 37 testcases/9 failures. See release/AZP10_LOCAL_EVIDENCE.json. These are deterministic synthetic fixture results, not vulnerability detection accuracy. Exact new and inherited runtime hashes verified against the staged Git tree. Primary CLI integration, schema registration, smoke commands and wheel membership checks added; their execution on a complete checkout is still pending. No final artifact build, independent browser/platform import, full regression suite, hosted CI, merge, publication or live transport.

Next offline candidate AZP-11 local user interface/dashboard, only after addressing integration gaps. Live execution and release remain blocked by earlier acceptance gates.
