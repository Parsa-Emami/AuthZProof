# AZP-12 — Offline performance and observability

Status: locally tested development candidate. No outbound telemetry, live API traffic, third-party monitoring service or required runtime dependency.

## Commands

```sh
authzproof benchmark --run standard --iterations 10 --log-events > standard.json
authzproof benchmark --run large --iterations 5 > large.json
authzproof benchmark --verify standard.json
authzproof benchmark --compare baseline.json current.json --threshold-bps 2000
authzproof benchmark --html large.json > metrics.html
```

Standalone source-mode alternative: `PYTHONPATH=src python -m authzproof.performance` with the same arguments. Run with trusted source and Python environment. The HTML metrics view is a standalone local file, not a live panel in AZP-11. No JavaScript or external assets.

## Methodology

Standard workload uses the 36-case fixed synthetic suite; large uses two 500-case semantic jobs plus 19 authn and seven mutation cases (1,026 total). Three to thirty serial measurements; each starts a fresh trusted Python child, constructs the fixed workload and executes one unmeasured warm-up, then measures one complete orchestration run using perf_counter_ns, process_time_ns and tracemalloc peak allocation. The parent verifies consistent output evidence hashes across samples, case counts, successful assertions and a digest of six relevant Python source files before/after. Report identity hashes canonical JSON; verifier rebuilds derived totals and compares digest. It is not signed provenance or an independent proof of execution.

Wall time and CPU time are nanoseconds; memory is traced Python allocations in bytes, not RSS, native memory or total process consumption. Startup, warm-up and fixture construction are outside sample timing; tracing adds overhead. CPU time is not system-wide utilization. Percentiles use nearest-rank, so P95/P99 equal the maximum for fewer than 20 samples. Environment includes Python implementation/version, OS, architecture and logical CPU count, not exact hardware/load equivalence. Reports contain no raw fixtures or hostname. Structured sample-complete events on stderr are optional, bounded and contain profile and ordinal only.

Default acceptance budgets: 60,000 ms parent deadline including worker startup/warm-up, 2,000 ms P95 measured wall latency, 32 MiB maximum traced Python allocation. Override with --deadline-ms, --p95-ms and --peak-bytes. Parent subprocess timeout aborts incomplete measurements; latency and allocation limits are post-measurement gates, not OS memory/CPU enforcement. KeyboardInterrupt in execution returns 130; signal-driven cleanup has not been independently tested. A failed/timed-out child yields no complete report. Run again to recover, no persistent state. Exit 0 pass, 1 budget/comparison failure with report, 2 invalid input/worker/deadline failure, 130 interruption.

Compare requires matching workload identity, environment metadata, iterations and budgets; compares wall P95, CPU P95 and maximum peak allocations. Default 2,000 basis points (20%) relative increase threshold. Changes flag candidates, not statistically proven regressions. Distinct source identities are allowed for version comparison. Workload changes block comparison; verification requires the current known workload definition. No claim of reproducibility of exact timing, throughput SLO, concurrent user capacity, general security or production readiness.

## Actual local results

Linux x86_64, CPython 3.13.5, five logical CPUs, instrumented synthetic runs:

| Profile | Samples | Cases per run | Wall P50 ms | Wall P95/P99 ms | CPU P95 ms | Max Python allocation bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| standard | 10 | 36 | 5.340899 | 9.552569 | 9.538525 | 54,086 |
| large | 5 | 1,026 | 126.782458 | 138.955162 | 138.902331 | 742,941 |

Both passed default budgets and generated consistent evidence. The attempted 10-sample large run was interrupted by the outer environment time limit; only the complete five-sample large run is reported. These are separate workloads with different sample counts, not comparable baselines. Raw measured reports: release/AZP12_STANDARD_BENCHMARK.json and release/AZP12_LARGE_BENCHMARK.json. No external benchmark or independent repetition.

Twelve new tests passed locally (9.421 seconds), including real worker samples, workload size, quantiles, tamper/drift, budget violations, simulated regression and incompatible environment, simulated timeout/failure followed by real recovery, bounded inputs, HTML and standalone CLI logging. Compileall passed. Actual OS signal cancellation, browser rendering, primary CLI/full suite, artifact build, independent platform/hardware benchmarks and hosted acceptance remain unverified. See release/AZP12_LOCAL_EVIDENCE.json. Actions remediation deferred; no merge or public release. Next offline candidate AZP-13 supply chain hardening and acceptance.
