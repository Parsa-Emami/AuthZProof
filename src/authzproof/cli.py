"""Offline authorization policy regression CLI."""
from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path

from .contracts import migrate_v1, schema_document
from .openapi import inspect_spec, load_spec

from .core import (InputError, markdown_plan, operations_from_spec, policy_cases,
                   read_json, sarif, validate_observations, verify)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="authzproof", description="Offline authorization contract regression checker. Never sends network requests.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="check local Python runtime")
    inspect = commands.add_parser("inspect", help="inspect local OpenAPI operation and server provenance")
    inspect.add_argument("--spec", required=True, type=Path)
    schema = commands.add_parser("schema", help="print bundled JSON Schema")
    schema.add_argument("kind", choices=("policy", "observations"))
    migrate = commands.add_parser("migrate", help="validate and canonicalize supported contract version")
    migrate.add_argument("--spec", required=True, type=Path)
    migrate.add_argument("--policy", required=True, type=Path)
    migrate.add_argument("--observations", type=Path)
    migrate.add_argument("--target-version", default="1")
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
        print(json.dumps({"tool": "AuthZProof", "version": "0.1.0", "python": platform.python_version(), "offline": True, "network_requests": False}, indent=2))
        return 0 if sys.version_info >= (3, 11) else 2
    try:
        if args.command == "schema":
            print(json.dumps(schema_document(args.kind), indent=2))
            return 0
        if args.command == "inspect":
            print(json.dumps(inspect_spec(load_spec(args.spec)), indent=2))
            return 0
        operations = operations_from_spec(load_spec(args.spec))
        policy = read_json(args.policy)
        cases = policy_cases(policy, operations)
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
        print(f"AuthZProof input error [{type(exc).__name__}]: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
