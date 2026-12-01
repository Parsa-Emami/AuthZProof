# AZP-11 — Local read-only dashboard

Status: offline development candidate with actual loopback HTTP and static browser-render evidence. Not a hosted application or live API scanner. No additional runtime dependencies.

## Start

```sh
authzproof dashboard --lab fixed
authzproof dashboard --lab vulnerable
authzproof dashboard --evidence current.json --baseline baseline.json
```

Source-mode alternative: `PYTHONPATH=src python -m authzproof.dashboard --lab fixed` (set PYTHONPATH for your shell). Open the exact private URL printed in the terminal. Port 0 (default) selects an available local port; --port accepts 0–65535. Stop with Ctrl+C. Do not publish or forward the URL. The random capability path changes each launch. The server is intentionally read-only, with one prevalidated snapshot at startup; restart to load another evidence file or baseline. No file-picker uploads, editing, live requests, database, cloud account or background scheduler.

## Workspace

Executive overview: case totals, passes, failures, findings, gate counts and overall PASS/BLOCKED; severity explicitly unassessed. Control coverage: expandable jobs and case results; filters by engine and case status. Findings explorer: search reason, finding/case hash or OWASP context; sort by engine, reason or ID. Search is ASCII, up to 80 characters; do not enter secrets because the query is part of the browser URL/history. Baseline: comparison counts, both evidence identities and blocking gates. Evidence inspector: run ID and SHA-256. Export center: complete snapshot as JSON, SARIF, JUnit or HTML attachment, independent of view filters. Raw evidence is intentionally not served. Dashboard does not assert actual API coverage, severity or authenticity.

Responsive server-rendered interface, system/light/dark modes, semantic HTML, labelled controls, native expandable details, keyboard skip link and visible focus, mobile table overflow contained in scroll regions. No JavaScript or third-party assets. Accessible design measures are not a WCAG certification.

## Local threat model

The standard-library HTTPServer binds exclusively to IPv4 loopback 127.0.0.1. Exact Host header required; reject foreign Origin and cross-site/same-site fetch metadata when present. Every data route needs the random 192-bit capability path; unrecognized routes return 404. Read-only GET routes with allowlisted parameters and export names; no upload, path-based file access, CORS, remote URLs or arbitrary request execution. Reject request bodies and transfer encoding on GET, cap URL length and parameter count; accepted sockets have a three-second inactivity timeout. Serial serving limits concurrency; it does not provide a strict total request deadline or local denial-of-service protection. Escaped markup, CSP default-src none (inline styles and same-origin form submission allowed), frame denial, no-store, nosniff, same-origin resource policy, no-referrer, disabled access logging. Errors do not echo request paths. No plaintext evidence export by the dashboard.

Capability URL is not user authentication: anyone on the machine with the URL may access the snapshot, and browser history or terminal output may expose it. Never expose this server through a proxy, tunnel, port forwarding, shared remote session or public host. Not hardened against hostile same-user processes, browser extensions, local denial of service or a compromised OS. Use trusted synthetic fixtures only. Hashes are structural integrity, not anonymization or signed provenance.

## Acceptance

Local Linux/Python 3.13.5 focused reconstruction: 63/63 tests pass (12 new + 51 inherited), compileall pass. Actual loopback requests via Python http.client tested overview, filters, theme, capability, Host/Origin and fetch-site rejection, non-GET rejection, query bounds, escaping, invalid evidence before binding and four downloads. Faulty versus fixed baseline snapshot: 36 cases, 28 pass, eight fail, twenty findings, one blocking gate. JSON/SARIF/JUnit export counts checked; HTML generated.

Chromium 144.0.7559.96 navigation to loopback was blocked by administrator policy; no browser-to-server end-to-end acceptance claimed. Offline HTML markup rendering was separately tested with browser network requests blocked: 1440x1000 light view, 390x844 dark filtered view, no page-level horizontal overflow at tested mobile viewport, keyboard skip-link focus and native details expansion. Both screenshots inspected locally. No actual browser form submission/download test, independent accessibility audit, Firefox/Safari/Windows/macOS test, or formal consumer import acceptance. Primary CLI integration and wheel membership check added but not executed against full checkout. See release/AZP11_LOCAL_EVIDENCE.json. Full regression suite, hosted CI, final artifacts, independent security review and public release gates remain open. No workflow change, manual CI rerun, merge, or public exposure.

Next offline phase: AZP-12 Performance & Observability, including measured resource budgets, benchmark methodology, cancellation and recovery.
