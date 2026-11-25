from __future__ import annotations

import json
from pathlib import Path
from typing import Any

MAX_BYTES = 2 * 1024 * 1024


class InputError(ValueError):
    pass


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise InputError("Duplicate JSON object member")
        result[key] = value
    return result


def _reject_constant(value: str) -> Any:
    raise InputError("Non-finite JSON number")


def read_json(path: str | Path) -> dict[str, Any]:
    try:
        with Path(path).open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise InputError("JSON input exceeds size limit")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                          parse_constant=_reject_constant)
    except InputError:
        raise
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        raise InputError(f"Cannot read JSON input: {type(exc).__name__}") from exc
    if not isinstance(data, dict):
        raise InputError("Expected a JSON object")
    return data


def exact_fields(value: Any, expected: set[str], label: str) -> None:
    if not isinstance(value, dict) or set(value) != expected:
        raise InputError(f"Unexpected or missing fields in {label}")
