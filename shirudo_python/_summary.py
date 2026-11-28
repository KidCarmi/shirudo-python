"""Read saved Shirudo status reports."""

import json
from dataclasses import dataclass
from typing import NoReturn, TypeVar


class StatusFormatError(ValueError):
    """The input cannot be read as a Shirudo status document."""


class UnsupportedSchemaError(StatusFormatError):
    """The report declares an unsupported integer schema version."""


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
            raise StatusFormatError(f"Duplicate JSON key {name[:80]!r}")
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

    return _read_summary(document)


_Scalar = TypeVar("_Scalar", str, bool)


def _field(document: dict[str, object], name: str, kind: type[_Scalar]) -> _Scalar:
    if name not in document:
        raise StatusFormatError(f"Missing field {name!r}")
    value = document[name]
    if not isinstance(value, kind):
        raise StatusFormatError(f"Invalid type for field {name!r}")
    return value


def _read_summary(
    document: object, *, unsupported: type[StatusFormatError] = StatusFormatError
) -> StatusSummary:
    if not isinstance(document, dict):
        raise StatusFormatError("Expected a JSON object")

    if "schema" not in document:
        raise StatusFormatError("Missing field 'schema'")
    schema = document["schema"]
    if type(schema) is not int:
        raise StatusFormatError("Expected 'schema' to be the integer 1")
    if schema != 1:
        raise unsupported("Expected 'schema' to be the integer 1")

    return StatusSummary(
        schema=schema,
        version_id=_field(document, "version_id", str),
        host=_field(document, "host", str),
        status=_field(document, "status", str),
        is_target=_field(document, "is_target", bool),
        is_operator=_field(document, "is_operator", bool),
        reason=None
        if "reason" in document and document["reason"] is None
        else _field(document, "reason", str),
    )
