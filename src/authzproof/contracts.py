from __future__ import annotations

import json
from importlib.resources import files
from typing import Any

from .input import InputError


class ContractVersionError(InputError):
    pass


def require_version(document: dict[str, Any], kind: str) -> None:
    if document.get("version") != "1":
        raise ContractVersionError(f"Unsupported {kind} version; supported version: 1")


def schema_document(kind: str) -> dict[str, Any]:
    if kind not in ("policy", "observations", "matrix", "scope", "semantic", "authn", "mutation", "orchestration", "report"):
        raise InputError("Unknown contract schema")
    return json.loads(files("authzproof").joinpath("schemas", f"{kind}-v1.json").read_text(encoding="utf-8"))


def migrate_v1(document: dict[str, Any], kind: str, target: str = "1") -> dict[str, Any]:
    require_version(document, kind)
    if target != "1":
        raise ContractVersionError("No migration path to requested version")
    key, identity = ("cases", "id") if kind == "policy" else ("observations", "case_id")
    if kind not in ("policy", "observations"):
        raise InputError("Unknown contract kind")
    return {"version": "1", key: sorted(document[key], key=lambda row: row[identity])}
