# Troubleshooting

| Symptom | Action |
| --- | --- |
| python not found | Install a trusted CPython 3.11+ interpreter. On Windows try py -3.13; on Linux/macOS python3. Use the same interpreter for all commands. |
| No module named authzproof | From checkout root use python scripts/dev.py cli doctor, or a verified installed wheel. Do not point PYTHONPATH to an unrelated checkout. |
| Optional YAML/schema tests skipped | Run developer doctor, provision approved test dependencies from the reviewed lock, then check --require-extras. Do not disable tests to obtain a green result. |
| toolchain_below_security_floor | Stop release build. Provision reviewed pip>=26.2.0 and setuptools>=84.1.0 and re-audit current advisories; do not bypass preflight. |
| Lock or wheel digest mismatch | Stop, quarantine the artifact and obtain the independently trusted expected digest; never regenerate the expected hash from suspect bytes. |
| JSON rejected after PowerShell redirect | Use PowerShell 7+ UTF-8 without BOM or explicitly capture UTF-8; regenerate evidence rather than editing hashes. |
| Exit 1 | Inspect assertion or gate output; intentional vulnerable fixtures return 1. A missing or changed baseline scope is not proof of remediation. |
| Exit 2 | Inspect stderr and argument help; check format, version, limits, required files and dependency availability. |
| Dashboard not reachable | Open the exact private loopback URL printed by the process, check it is still running, choose port 0 or another available port. Never tunnel or bypass managed browser restrictions. |
| Benchmark timeout | Use a bounded deadline and repeat with identical reviewed workload/environment. Preserve failed/partial evidence separately; do not report incomplete measurements as success. |
| GitHub Actions fails before jobs start | Inspect GitHub annotations, billing/quota and runner settings when Actions remediation resumes. Local tests do not replace required hosted acceptance. |
| Installation/uninstall fails | Use the dedicated environment's interpreter and verified wheel. Do not modify shared Python or fetch unreviewed packages as a workaround. |

For a bug report include a minimal synthetic fixture, exact commit, OS/Python version, command and observed exit code. Remove sensitive paths, capability URLs, real tokens, names and proprietary inputs. Use the private security reporting process for suspected vulnerabilities. See [security policy](../SECURITY.md) and [contribution guide](../CONTRIBUTING.md).
