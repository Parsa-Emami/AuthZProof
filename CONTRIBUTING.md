# Contributing

The repository is currently private with MIT-licensed source. Contributions require authorized repository access. Use synthetic fixtures only; no real credentials, production data, proprietary code or live scanning features. See [LICENSE](LICENSE) and [SECURITY.md](SECURITY.md).

## Development

Use a trusted checkout and Python 3.11+. No core dependency installation is needed.

```sh
python scripts/dev.py doctor
python scripts/dev.py cli --help
python scripts/dev.py check
python scripts/dev.py check --require-extras
```

Provision optional dependencies via [reviewed supply-chain locks](docs/SUPPLY_CHAIN.md); do not bypass build floors. See [quickstart](docs/QUICKSTART.md), [portability](docs/PORTABILITY.md), [CLI](docs/CLI_REFERENCE.md) and [SDK](docs/SDK_REFERENCE.md).

## Pull request checklist

- Describe the problem and expected behavior, with minimal synthetic fixtures and tests for positive and negative paths.
- Preserve bounded inputs, offline safety, explicit contracts and zero required runtime dependencies.
- Record exact commit, platform, Python, commands, exit codes, test counts and skips. Full extras must not skip tests.
- Document security and privacy impact, dependency/license provenance, known limitations and migration implications.
- Keep private audit files and capability URLs out of commits. Do not claim release acceptance based on partial tests or structural hashes.

Use `python scripts/dev.py acceptance --commit FULL_SHA --require-extras` from a trusted full clone after local checks. Hosted CI and independent release reviews remain separate gates. Do not merge or publish to work around a failing check. See [alpha gate](docs/ALPHA_RELEASE_GATE.md).
