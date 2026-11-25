from __future__ import annotations

import hashlib
import json
from typing import Any

from .contracts import require_version
from .core import MAX_CASES, TEST_TYPES, _identifier, policy_cases
from .input import InputError, MAX_BYTES, exact_fields

MAX_ENTITIES = 500
MAX_RULES = 500
MAX_RELATIONS = 5000
MAX_EVALUATIONS = 1000000


class MatrixError(InputError):
    pass


def _choice(value, choices, label):
    if not isinstance(value, str) or value not in choices:
        raise MatrixError(f"Invalid {label}")
    return value


def _rows(value, limit, label, minimum=0):
    if not isinstance(value, list) or not minimum <= len(value) <= limit:
        raise MatrixError(f"Invalid {label} count")
    return value


def _ids(value, limit, label, minimum=0):
    ids = [_identifier(v, label) for v in _rows(value, limit, label, minimum)]
    if len(ids) != len(set(ids)):
        raise MatrixError(f"Duplicate {label}")
    return sorted(ids)


def _attrs(value):
    if not isinstance(value, dict) or len(value) > 32:
        raise MatrixError("Invalid attribute map")
    return {_identifier(k, "attribute key"): _identifier(v, "attribute value")
            for k, v in value.items()}


def _entities(rows, kind):
    fields = {"id", "tenant", "attributes"}
    fields |= {"role", "scopes"} if kind == "actor" else {"owner"}
    out = {}
    for row in _rows(rows, MAX_ENTITIES, kind, 1):
        exact_fields(row, fields, kind)
        ident = _identifier(row["id"], kind)
        if ident in out:
            raise MatrixError(f"Duplicate {kind} ID")
        item = {"id": ident, "tenant": _identifier(row["tenant"], "tenant"),
                "attributes": _attrs(row["attributes"])}
        if kind == "actor":
            item.update(role=_identifier(row["role"], "role"),
                        scopes=_ids(row["scopes"], 32, "scope"))
        else:
            item["owner"] = None if row["owner"] is None else _identifier(row["owner"], "owner")
        out[ident] = item
    return out


def _rules(rows, scope, roles):
    out = {}
    fields = {"id", "model", "operations", "roles", "scopes", "actor_attributes",
              "resource_attributes", "tenant", "ownership", "relation",
              "allowed", "expected_status", "test_type"}
    for row in _rows(rows, MAX_RULES, "rules"):
        exact_fields(row, fields, "rule")
        rid = _identifier(row["id"], "rule")
        if rid in out:
            raise MatrixError("Duplicate rule ID")
        model = _choice(row["model"], ("RBAC", "ABAC", "ReBAC"), "model")
        ops = _ids(row["operations"], MAX_ENTITIES, "rule operation", 1)
        selected_roles = _ids(row["roles"], MAX_ENTITIES, "rule role")
        if not set(ops) <= scope.keys() or not set(selected_roles) <= roles:
            raise MatrixError("Rule references unknown operation or role")
        scopes = _ids(row["scopes"], 32, "rule scope")
        aa, ra = _attrs(row["actor_attributes"]), _attrs(row["resource_attributes"])
        tenant = _choice(row["tenant"], ("any", "same", "cross"), "tenant selector")
        ownership = _choice(row["ownership"], ("any", "owner", "non_owner", "unowned"), "ownership")
        relation = None if row["relation"] is None else _identifier(row["relation"], "relation")
        if model == "RBAC" and not selected_roles:
            raise MatrixError("RBAC rule requires explicit roles")
        if model == "ABAC" and not (aa or ra or scopes or tenant != "any" or ownership != "any"):
            raise MatrixError("ABAC rule requires an attribute, scope, tenant or ownership predicate")
        if model == "ReBAC" and relation is None:
            raise MatrixError("ReBAC rule requires an explicit relation")
        allowed, status = row["allowed"], row["expected_status"]
        if type(allowed) is not bool or type(status) is not int:
            raise MatrixError("Invalid rule expectation types")
        if (allowed and not 200 <= status <= 299) or (not allowed and status not in (401, 403, 404)):
            raise MatrixError("Invalid rule expectation status")
        kind = _choice(row["test_type"], TEST_TYPES, "test type")
        out[rid] = dict(id=rid, model=model, operations=ops, roles=selected_roles, scopes=scopes,
                        actor_attributes=aa, resource_attributes=ra, tenant=tenant,
                        ownership=ownership, relation=relation, allowed=allowed,
                        expected_status=status, test_type=kind)
    return [out[key] for key in sorted(out)]


def _match(rule, operation, actor, resource, relations):
    if operation not in rule["operations"]:
        return False
    if rule["roles"] and actor["role"] not in rule["roles"]:
        return False
    if not set(rule["scopes"]) <= set(actor["scopes"]):
        return False
    for obj, key in ((actor, "actor_attributes"), (resource, "resource_attributes")):
        if any(obj["attributes"].get(k) != v for k, v in rule[key].items()):
            return False
    tenant = "same" if actor["tenant"] == resource["tenant"] else "cross"
    owner = resource["owner"]
    ownership = "unowned" if owner is None else "owner" if owner == actor["id"] else "non_owner"
    if rule["tenant"] not in ("any", tenant) or rule["ownership"] not in ("any", ownership):
        return False
    return rule["relation"] is None or (actor["id"], rule["relation"], resource["id"]) in relations


def _digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def _summary(rows):
    counts = {state: 0 for state in ("allow", "deny", "unknown", "conflict")}
    for row in rows:
        counts[row["state"]] += 1
    total = len(rows)
    known = counts["allow"] + counts["deny"]
    return dict(total=total, resolved=known, **counts,
                expectation_coverage_pct=round(100 * known / total, 2) if total else None,
                positive_control=counts["allow"] > 0, negative_control=counts["deny"] > 0)


def generate_matrix(document: dict[str, Any], operations: dict[str, Any]) -> dict[str, Any]:
    exact_fields(document, {"version", "actors", "resources", "operation_resources", "relations", "rules"}, "matrix")
    require_version(document, "matrix")
    actors = _entities(document["actors"], "actor")
    resources = _entities(document["resources"], "resource")
    if any(r["owner"] is not None and r["owner"] not in actors for r in resources.values()):
        raise MatrixError("Resource owner references unknown actor")
    scope = {}
    for row in _rows(document["operation_resources"], MAX_ENTITIES, "operation scopes", 1):
        exact_fields(row, {"operation_id", "resource_ids"}, "operation scope")
        op = _identifier(row["operation_id"], "operation")
        ids = _ids(row["resource_ids"], MAX_ENTITIES, "resource reference", 1)
        if op in scope or op not in operations or not set(ids) <= resources.keys():
            raise MatrixError("Duplicate or unknown operation/resource scope")
        scope[op] = ids
    relations = set()
    for row in _rows(document["relations"], MAX_RELATIONS, "relations"):
        exact_fields(row, {"actor_id", "relation", "resource_id"}, "relation")
        edge = tuple(_identifier(row[k], k) for k in ("actor_id", "relation", "resource_id"))
        if edge[0] not in actors or edge[2] not in resources or edge in relations:
            raise MatrixError("Duplicate or unknown relation endpoint")
        relations.add(edge)
    rules = _rules(document["rules"], scope, {a["role"] for a in actors.values()})
    count = len(actors) * sum(len(ids) for ids in scope.values())
    if count > MAX_CASES or count * max(1, len(rules)) > MAX_EVALUATIONS:
        raise MatrixError("Matrix evaluation budget exceeded")
    rows, cases = [], []
    used = set()
    for op in sorted(scope):
        for aid in sorted(actors):
            actor = actors[aid]
            for rid in scope[op]:
                resource = resources[rid]
                case_id = "mx-" + _digest(["matrix-v1", op, aid, rid])
                if case_id in used:
                    raise MatrixError("Generated case ID collision")
                used.add(case_id)
                matching = [rule for rule in rules if _match(rule, op, actor, resource, relations)]
                outcomes = {(r["allowed"], r["expected_status"], r["test_type"]) for r in matching}
                row = dict(case_id=case_id, operation_id=op, actor_id=aid, resource_id=rid,
                           matched_rules=[r["id"] for r in matching],
                           models=sorted({r["model"] for r in matching}), state="unknown",
                           expected_status=None, test_type=None)
                if len(outcomes) > 1:
                    row["state"] = "conflict"
                elif outcomes:
                    allowed, status, kind = next(iter(outcomes))
                    row.update(state="allow" if allowed else "deny", expected_status=status, test_type=kind)
                    cases.append(dict(id=case_id, operation_id=op, test_type=kind,
                                      actor=dict(role=actor["role"], tenant_id=actor["tenant"]),
                                      target_tenant_id=resource["tenant"], allowed=allowed,
                                      expected_status=status))
                rows.append(row)
    summary = _summary(rows)
    by_operation = {}
    for op in sorted(scope):
        by_operation[op] = _summary([r for r in rows if r["operation_id"] == op])
    excluded = sorted(set(operations) - set(scope))
    matched = {rid for row in rows for rid in row["matched_rules"]}
    policy = {"version": "1", "cases": sorted(cases, key=lambda c: c["id"])}
    if cases:
        policy_cases(policy, operations)
    return dict(version="1", offline=True, network_requests=False,
                summary=summary, by_operation=by_operation,
                excluded_operation_ids=excluded,
                unused_rule_ids=[r["id"] for r in rules if r["id"] not in matched],
                complete_expectations=not (summary["unknown"] or summary["conflict"] or excluded),
                complete_controls=all(s["positive_control"] and s["negative_control"] for s in by_operation.values()),
                expectation_digest=_digest([rows, policy, excluded]),
                rows=rows, policy=policy,
                limitation="Declared synthetic expectation coverage only; no API requests or security proof.")


def export_policy(report: dict[str, Any], allow_partial: bool = False) -> dict[str, Any]:
    if report["summary"]["conflict"]:
        raise MatrixError("Cannot export policy with conflicting expectations")
    if not allow_partial and not report["complete_expectations"]:
        raise MatrixError("Incomplete expectations; use report or explicitly allow partial export")
    policy = report["policy"]
    if not policy["cases"]:
        raise MatrixError("No resolved cases to export")
    if len(json.dumps(policy, indent=2).encode("utf-8")) + 1 > MAX_BYTES:
        raise MatrixError("Generated policy exceeds supported input size")
    return policy
