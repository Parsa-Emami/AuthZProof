"""Offline authorization policy regression CLI."""
from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path

from . import __version__
from .contracts import migrate_v1, schema_document
from .openapi import inspect_spec, load_spec
from .matrix import generate_matrix, export_policy
from .scope import ScopeError, scope_plan, check_scope
from .fixture_transport import FixtureError, simulate
from .semantic import evaluate as evaluate_semantic, lab as semantic_lab
from .authn import evaluate as evaluate_authn, lab as authn_lab
from .mutation import evaluate as evaluate_mutation, lab as mutation_lab
from .orchestration import configure_parser as configure_orchestration, execute as execute_orchestration
from .reporting import configure_parser as configure_reporting, execute as execute_reporting
from .dashboard import configure_parser as configure_dashboard, execute as execute_dashboard
from .performance import configure_parser as configure_performance, execute as execute_performance

from .core import (InputError, markdown_plan, operations_from_spec, policy_cases,
                   read_json, sarif, validate_observations, verify)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="authzproof", description="Offline authorization contract regression checker. Never sends network requests.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="check local Python runtime")
    inspect = commands.add_parser("inspect", help="inspect local OpenAPI operation and server provenance")
    inspect.add_argument("--spec", required=True, type=Path)
    schema = commands.add_parser("schema", help="print bundled JSON Schema")
    schema.add_argument("kind", choices=("policy", "observations", "matrix", "scope", "semantic", "authn", "mutation", "orchestration", "report"))
    benchmark = commands.add_parser("benchmark", help="measure and compare synthetic workload performance offline")
    configure_performance(benchmark)
    dashboard = commands.add_parser("dashboard", help="serve a read-only synthetic evidence snapshot on loopback")
    configure_dashboard(dashboard)
    reporting = commands.add_parser("report", help="render verified synthetic evidence in JSON, SARIF, JUnit or HTML")
    configure_reporting(reporting)
    orchestration = commands.add_parser("orchestration", help="aggregate synthetic checks and compare evidence offline")
    configure_orchestration(orchestration)
    mutation = commands.add_parser("mutation", help="check synthetic field access and replay schedules offline")
    mutation_source = mutation.add_mutually_exclusive_group(required=True)
    mutation_source.add_argument("--lab", choices=("fixed", "vulnerable"))
    mutation_source.add_argument("--fixture", type=Path)
    authn = commands.add_parser("authn", help="check synthetic OAuth2/OIDC claim contracts offline")
    authn_source = authn.add_mutually_exclusive_group(required=True)
    authn_source.add_argument("--lab", action="store_true")
    authn_source.add_argument("--fixture", type=Path)
    semantic = commands.add_parser("semantic", help="check synthetic resource and effect expectations offline")
    source = semantic.add_mutually_exclusive_group(required=True)
    source.add_argument("--lab", choices=("fixed", "vulnerable"))
    source.add_argument("--fixture", type=Path)
    scope = commands.add_parser("scope", help="review or simulate a local scope manifest; never executes requests")
    scope.add_argument("--spec", required=True, type=Path)
    scope.add_argument("--matrix", required=True, type=Path)
    scope.add_argument("--manifest", type=Path)
    scope.add_argument("--confirm", help="explicit SHA-256 confirmation of reviewed manifest")
    scope.add_argument("--stop-file", type=Path, help="existing parent directory; file presence stops dry run")
    matrix = commands.add_parser("matrix", help="generate explicit offline authorization expectations")
    matrix.add_argument("--spec", required=True, type=Path)
    matrix.add_argument("--matrix", required=True, type=Path)
    matrix.add_argument("--format", choices=("report", "policy"), default="report")
    matrix.add_argument("--allow-partial", action="store_true", help="explicitly export resolved cases only")
    matrix.add_argument("--require-complete", action="store_true", help="fail on missing expectations or controls")
    migrate = commands.add_parser("migrate", help="validate and canonicalize supported contract version")
    migrate.add_argument("--spec", required=True, type=Path)
    migrate.add_argument("--policy", required=True, type=Path)
    migrate.add_argument("--observations", type=Path)
    migrate.add_argument("--target-version", default="1")
    replay = commands.add_parser("simulate", help="offline synthetic fixture outcomes; no transport or permit")
    replay.add_argument("--spec", required=True, type=Path)
    replay.add_argument("--policy", required=True, type=Path)
    replay.add_argument("--fixture", required=True, type=Path)
    replay.add_argument("--timeout-ms", type=int, default=1000)
    replay.add_argument("--budget-ms", type=int, default=10000)
    plan = commands.add_parser("plan", help="generate test matrix from OpenAPI JSON and policy JSON")
    check = commands.add_parser("verify", help="compare recorded HTTP status observations to policy")
    for sub in (plan, check):
        sub.add_argument("--spec", required=True, type=Path, help="OpenAPI 3.0/3.1 JSON or optional YAML document")
        sub.add_argument("--policy", required=True, type=Path, help="Authorization policy JSON")
    plan.add_argument("--format", choices=("markdown", "json"), default="markdown")
    check.add_argument("--observations", required=True, type=Path, help="JSON file with case_id and status only")
    check.add_argument("--format", choices=("json", "sarif"), default="json")
    args = parser.parse_args(argv)
    if args.command == "doctor":
        print(json.dumps({"tool": "AuthZProof", "version": __version__, "python": platform.python_version(), "offline": True, "network_requests": False}, indent=2))
        return 0 if sys.version_info >= (3, 11) else 2
    try:
        if args.command == "schema":
            print(json.dumps(schema_document(args.kind), indent=2))
            return 0
        if args.command == "benchmark":
            return execute_performance(args)
        if args.command == "dashboard":
            return execute_dashboard(args)
        if args.command == "report":
            return execute_reporting(args)
        if args.command == "orchestration":
            return execute_orchestration(args)
        if args.command == "mutation":
            result = mutation_lab(args.lab) if args.lab else evaluate_mutation(read_json(args.fixture))
            print(json.dumps(result, indent=2))
            return 1 if result["summary"]["failed"] or not result["complete_controls"] else 0
        if args.command == "authn":
            result = authn_lab() if args.lab else evaluate_authn(read_json(args.fixture))
            print(json.dumps(result, indent=2))
            return 1 if result["summary"]["failed"] or not result["complete_controls"] else 0
        if args.command == "semantic":
            result = semantic_lab(args.lab) if args.lab else evaluate_semantic(read_json(args.fixture))
            print(json.dumps(result, indent=2))
            return 1 if result["summary"]["failed"] or not result["complete_controls"] else 0
        if args.command == "inspect":
            print(json.dumps(inspect_spec(load_spec(args.spec)), indent=2))
            return 0
        operations = operations_from_spec(load_spec(args.spec))
        if args.command == "scope":
            result = scope_plan(generate_matrix(read_json(args.matrix), operations), operations)
            if args.manifest is None:
                if args.confirm is not None or args.stop_file is not None:
                    raise ScopeError("manifest_required")
            else:
                if args.stop_file is None:
                    raise ScopeError("stop_file_required")
                manifest_path = args.manifest.absolute()
                result = check_scope(read_json(manifest_path), result, confirm=args.confirm,
                                     stop_file=args.stop_file,
                                     manifest_loader=lambda: read_json(manifest_path))
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "matrix":
            result = generate_matrix(read_json(args.matrix), operations)
            incomplete = not result["complete_expectations"] or not result["complete_controls"]
            if args.format == "policy":
                if args.require_complete and incomplete:
                    raise InputError("Matrix is missing expectations or controls")
                print(json.dumps(export_policy(result, args.allow_partial), indent=2))
                return 0
            print(json.dumps(result, indent=2))
            return 1 if result["summary"]["conflict"] or (args.require_complete and incomplete) else 0
        policy = read_json(args.policy)
        cases = policy_cases(policy, operations)
        if args.command == "simulate":
            try:
                result = simulate({case["id"]: case["expected_status"] for case in cases},
                                  read_json(args.fixture), timeout_ms=args.timeout_ms, budget_ms=args.budget_ms)
            except FixtureError as exc:
                raise InputError(str(exc)) from exc
            print(json.dumps(result, indent=2))
            return 1 if result["summary"]["failed"] else 0
        if args.command == "migrate":
            if args.observations is None:
                result = migrate_v1(policy, "policy", args.target_version)
            else:
                observations = read_json(args.observations)
                validate_observations(observations, cases)
                result = migrate_v1(observations, "observations", args.target_version)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if args.command == "plan":
            if args.format == "markdown":
                print(markdown_plan(cases, operations), end="")
            else:
                print(json.dumps({"version": "1", "operations": operations, "cases": cases, "offline": True}, indent=2))
            return 0
        observed = validate_observations(read_json(args.observations), cases)
        report = verify(cases, observed)
        print(json.dumps(sarif(report) if args.format == "sarif" else report, indent=2))
        return 1 if report["summary"]["failed"] else 0
    except InputError as exc:
        if args.command == "scope":
            print(json.dumps({"decision": "denied", "reason": str(exc) if isinstance(exc, ScopeError) else "invalid_input",
                              "dry_run": True, "network_requests": False, "execution_authorized": False}))
            return 2
        print(f"AuthZProof input error [{type(exc).__name__}]: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
