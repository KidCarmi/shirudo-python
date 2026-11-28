"""Read saved Shirudo status reports."""

import json
from dataclasses import dataclass
from typing import NoReturn

__all__ = ["StatusFormatError", "StatusSummary", "parse_status"]


class StatusFormatError(ValueError):
    """The input cannot be read as a schema-1 status summary."""


@dataclass(frozen=True, slots=True)
class StatusSummary:
    """The identity, roles, and verdict reported by `shirudo status --json`."""

    schema: int
    version_id: str
    host: str
    status: str
    is_target: bool
    is_operator: bool
    reason: str | None


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = {}
    for name, value in pairs:
        if name in result:
            raise StatusFormatError(f"Duplicate JSON key {name!r}")
        result[name] = value
    return result


def _reject_constant(token: str) -> NoReturn:
    raise StatusFormatError(f"Invalid JSON constant {token!r}")


def parse_status(payload: str | bytes) -> StatusSummary:
    """Read a JSON document from text or UTF-8 bytes.

    Validate the summary fields and ignore additional fields. Raise
    StatusFormatError for malformed documents and unsupported schema versions.
    """
    if not isinstance(payload, (str, bytes)):
        raise TypeError("payload must be str or bytes")

    try:
        if isinstance(payload, bytes):
            payload = payload.decode("utf-8")
        document = json.loads(
            payload, object_pairs_hook=_unique_object, parse_constant=_reject_constant
        )
    except StatusFormatError:
        raise
    except (ValueError, RecursionError) as exc:
        raise StatusFormatError(f"Invalid status JSON: {exc}") from exc

    if not isinstance(document, dict):
        raise StatusFormatError("Expected a JSON object")

    if "schema" not in document:
        raise StatusFormatError("Missing field 'schema'")
    schema = document["schema"]
    if type(schema) is not int or schema != 1:
        raise StatusFormatError("Expected 'schema' to be the integer 1")

    expected_types = {
        "version_id": (str,),
        "host": (str,),
        "status": (str,),
        "is_target": (bool,),
        "is_operator": (bool,),
        "reason": (str, type(None)),
    }
    fields = {}
    for name, types in expected_types.items():
        if name not in document:
            raise StatusFormatError(f"Missing field {name!r}")
        value = document[name]
        if not isinstance(value, types):
            raise StatusFormatError(f"Invalid type for field {name!r}")
        fields[name] = value
    return StatusSummary(schema=schema, **fields)
