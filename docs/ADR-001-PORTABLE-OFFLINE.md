# ADR-001 — Portable offline developer workflow

Status: accepted for development candidate; independent platform acceptance pending.

Context: platform-specific shell prefixes and old installation guidance made developer workflows inconsistent and could accidentally fetch unreviewed build tools.

Decision: keep the core standard-library only; use one Python launcher for source CLI, diagnostics and acceptance, preserving exit codes and explicit UTF-8 without invoking a shell. Keep installation separate and manual using independently authenticated wheelhouse locks and a verified candidate wheel. Maintain local-only dashboard and synthetic-only test scope. Do not alter hosted workflows while Actions remediation is deferred.

Alternatives: per-shell wrappers (duplication and quoting drift); mandatory package manager/container (additional prerequisites and provenance burden); default online installer (unreviewed dependency acquisition). Rejected for the current offline-first scope.

Consequences: contributors can run source without building or installing; actual OS/interpreter compatibility still requires independent testing. No sandbox or cryptographic provenance is established by the launcher. No automatic version upgrade, real dependency lock or release approval. Review this decision when live execution, supported interpreter versions or distribution policy changes.
