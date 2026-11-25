from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from .input import InputError, MAX_BYTES, MAX_DEPTH, read_json

METHODS = frozenset({"get", "put", "post", "delete", "patch", "head", "options", "trace"})
IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
VERSION = re.compile(r"3\.[01]\.[0-9]+")
MAX_NODES = 200000
MAX_OPERATIONS = 10000
MAX_REF_HOPS = 32


class SpecError(InputError):
    pass


def _json_tree(value: Any) -> None:
    import math
    stack = [(value, 1)]
    count = 0
    while stack:
        item, depth = stack.pop()
        count += 1
        if count > MAX_NODES or depth > MAX_DEPTH:
            raise SpecError("OpenAPI document exceeds structural limits")
        if isinstance(item, dict):
            if any(not isinstance(k, str) for k in item):
                raise SpecError("OpenAPI mapping keys must be strings")
            stack.extend((v, depth + 1) for v in item.values())
        elif isinstance(item, list):
            stack.extend((v, depth + 1) for v in item)
        elif item is not None and type(item) not in (str, bool, int, float):
            raise SpecError("OpenAPI requires JSON-compatible scalar values")
        elif isinstance(item, float) and not math.isfinite(item):
            raise SpecError("OpenAPI requires finite numbers")


def _yaml(text: str) -> dict[str, Any]:
    try:
        import yaml
    except ImportError as exc:
        raise SpecError("YAML support requires the optional authzproof[yaml] extra") from exc

    class StrictLoader(yaml.SafeLoader):
        pass

    StrictLoader.yaml_implicit_resolvers = {
        key: [(tag, regex) for tag, regex in rows
              if tag not in ("tag:yaml.org,2002:bool", "tag:yaml.org,2002:timestamp")]
        for key, rows in yaml.SafeLoader.yaml_implicit_resolvers.items()
    }
    StrictLoader.add_implicit_resolver("tag:yaml.org,2002:bool",
                                       re.compile(r"^(?:true|false|True|False|TRUE|FALSE)$"), list("tTfF"))

    def mapping(loader, node):
        result = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=True)
            if not isinstance(key, str) or key in result:
                raise SpecError("YAML mapping keys must be unique strings")
            result[key] = loader.construct_object(value_node, deep=True)
        return result

    StrictLoader.add_constructor("tag:yaml.org,2002:map", mapping)
    try:
        depth = 0
        for count, event in enumerate(yaml.parse(text, Loader=StrictLoader), 1):
            if count > MAX_NODES:
                raise SpecError("YAML event limit exceeded")
            if isinstance(event, yaml.events.AliasEvent) or getattr(event, "anchor", None) is not None:
                raise SpecError("YAML anchors and aliases are not supported")
            if getattr(event, "tag", None) is not None:
                raise SpecError("Explicit YAML tags are not supported")
            if isinstance(event, (yaml.events.MappingStartEvent, yaml.events.SequenceStartEvent)):
                depth += 1
                if depth > MAX_DEPTH:
                    raise SpecError("YAML nesting limit exceeded")
            elif isinstance(event, (yaml.events.MappingEndEvent, yaml.events.SequenceEndEvent)):
                depth -= 1
        data = yaml.load(text, Loader=StrictLoader)
    except (yaml.YAMLError, ValueError, RecursionError, OverflowError) as exc:
        if isinstance(exc, InputError):
            raise
        raise SpecError("Invalid or unsupported YAML document") from exc
    if not isinstance(data, dict):
        raise SpecError("OpenAPI document must be an object")
    _json_tree(data)
    return data


def load_spec(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    if path.suffix.lower() not in (".yaml", ".yml"):
        return read_json(path)
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise SpecError("OpenAPI input exceeds size limit")
        text = raw.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        raise SpecError("Cannot read YAML input") from exc
    return _yaml(text)


def _pointer(root: dict[str, Any], ref: Any) -> Any:
    if not isinstance(ref, str) or not ref.startswith("#") or len(ref) > 4096:
        raise SpecError("Only same-document JSON Pointer references are supported")
    if re.search(r"%(?![0-9A-Fa-f]{2})", ref):
        raise SpecError("Malformed reference encoding")
    try:
        fragment = unquote(ref[1:], errors="strict")
    except UnicodeError as exc:
        raise SpecError("Malformed reference encoding") from exc
    if not fragment:
        return root
    if not fragment.startswith("/"):
        raise SpecError("Only JSON Pointer fragments are supported")
    current: Any = root
    for token in fragment[1:].split("/"):
        if re.search(r"~(?![01])", token):
            raise SpecError("Malformed JSON Pointer escape")
        key = token.replace("~1", "/").replace("~0", "~")
        if isinstance(current, dict) and key in current:
            current = current[key]
        elif isinstance(current, list) and re.fullmatch(r"0|[1-9][0-9]{0,8}", key) and int(key) < len(current):
            current = current[int(key)]
        else:
            raise SpecError("Unresolved local reference")
    return current


def _validate_refs(root: dict[str, Any]) -> None:
    stack: list[Any] = [root]
    refs = 0
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            if "$ref" in item:
                refs += 1
                if refs > MAX_OPERATIONS:
                    raise SpecError("Reference count limit exceeded")
                _pointer(root, item["$ref"])
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)


def _path_item(root: dict[str, Any], item: Any) -> dict[str, Any]:
    seen: set[int] = set()
    for _ in range(MAX_REF_HOPS + 1):
        if not isinstance(item, dict):
            raise SpecError("Path item must be an object")
        if "$ref" not in item:
            return item
        if set(item) != {"$ref"}:
            raise SpecError("Path item reference siblings are unsupported")
        if id(item) in seen:
            raise SpecError("Cyclic path item reference")
        seen.add(id(item))
        item = _pointer(root, item["$ref"])
    raise SpecError("Path item reference hop limit exceeded")


def _servers(obj: dict[str, Any]) -> int | None:
    if "servers" not in obj:
        return None
    rows = obj["servers"]
    if not isinstance(rows, list) or len(rows) > 100:
        raise SpecError("Invalid server list")
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("url"), str) or not 1 <= len(row["url"]) <= 4096:
            raise SpecError("Server URL must be a nonempty bounded string")
    return len(rows)


def inspect_spec(spec: dict[str, Any]) -> dict[str, Any]:
    _json_tree(spec)
    version = spec.get("openapi")
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        raise SpecError("OpenAPI 3.0.x or 3.1.x is required")
    paths = spec.get("paths")
    if not isinstance(paths, dict) or not paths:
        raise SpecError("OpenAPI paths must be a nonempty object")
    _validate_refs(spec)
    root_servers = _servers(spec)
    operations = {}
    provenance = {}
    for path, raw_item in sorted(paths.items()):
        if path.startswith("x-"):
            continue
        if not path.startswith("/") or len(path) > 2048 or any(ord(ch) < 32 or ord(ch) == 127 for ch in path):
            raise SpecError("Invalid OpenAPI path")
        item = _path_item(spec, raw_item)
        path_servers = _servers(item)
        for method, entry in sorted(item.items()):
            if method not in METHODS:
                continue
            if not isinstance(entry, dict) or "$ref" in entry:
                raise SpecError("Operation must be an inline object")
            operation_id = entry.get("operationId")
            if not isinstance(operation_id, str) or not IDENTIFIER.fullmatch(operation_id):
                raise SpecError("Operation requires a safe explicit operationId")
            if operation_id in operations:
                raise SpecError("Duplicate OpenAPI operationId")
            if len(operations) >= MAX_OPERATIONS:
                raise SpecError("Operation count limit exceeded")
            operations[operation_id] = {"method": method.upper(), "path": path}
            op_servers = _servers(entry)
            if op_servers is not None and op_servers > 0:
                source, count = "operation", op_servers
            elif path_servers is not None and path_servers > 0:
                source, count = "path", path_servers
            elif root_servers is not None and root_servers > 0:
                source, count = "document", root_servers
            else:
                source, count = "implicit", 1
            provenance[operation_id] = {"declared_server_source": source, "declared_server_count": count}
    if not operations:
        raise SpecError("No operations with operationId found")
    return {"openapi": version, "operations": dict(sorted(operations.items())),
            "server_provenance": dict(sorted(provenance.items())),
            "network_requests": False, "server_urls_validated_for_execution": False}


def operations_from_spec(spec: dict[str, Any]) -> dict[str, dict[str, str]]:
    return inspect_spec(spec)["operations"]
