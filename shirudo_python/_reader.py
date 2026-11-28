"""Decode the wire types declared by the schema-1 status models."""

import json
import re
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from types import MappingProxyType, UnionType
from typing import Any, TypeVar, get_args, get_origin

from ._summary import (
    StatusFormatError,
    StatusSummary,
    UnsupportedSchemaError,
    _read_summary,
    _reject_constant,
    _unique_object,
)
from .report import MISSING, Event, Missing, StatusReport, UpatchTree

MAX_REPORT_BYTES = 8 * 1024 * 1024  # Upstream's maximum JSON output buffer.
MAX_REPORT_DEPTH = 64
MAX_REPORT_STRUCTURAL_TOKENS = 262_144
_Record = TypeVar("_Record")
_SURROGATE = re.compile("[\ud800-\udfff]")


class StatusLimitError(StatusFormatError):
    """A report exceeds a bounded reader's input limits."""


def _bounded_text(payload: str | bytes) -> str:
    if not isinstance(payload, (str, bytes)):
        raise TypeError("payload must be str or bytes")
    if len(payload) > MAX_REPORT_BYTES:
        raise StatusLimitError("Status report exceeds the 8 MiB limit")
    if isinstance(payload, bytes):
        return payload.decode("utf-8")
    if not payload.isascii() and len(payload.encode("utf-8")) > MAX_REPORT_BYTES:
        raise StatusLimitError("Status report exceeds the 8 MiB limit")
    return payload


def _check_structure(text: str) -> None:
    # Count before json.loads allocates a list or dict for each container.
    # The JSON decoder handles syntax. Escaped quotes and brackets inside
    # strings must not affect either limit.
    depth = tokens = 0
    in_string = escaped = False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "{[":
            depth += 1
            tokens += 1
            if depth > MAX_REPORT_DEPTH:
                raise StatusLimitError("Status report exceeds the nesting limit")
        elif char in "}]":
            depth -= 1
            if depth < 0:
                raise StatusFormatError("Unexpected closing bracket in status JSON")
        elif char == ",":
            tokens += 1
        if tokens > MAX_REPORT_STRUCTURAL_TOKENS:
            raise StatusLimitError("Status report exceeds the structural token limit")


def _bounded_int(token: str) -> int:
    # Upstream emits at most 64-bit integers. Bound conversion work even on
    # Python builds where the interpreter's decimal conversion cap is disabled.
    if len(token.lstrip("-")) > 128:
        raise StatusLimitError("Status JSON integer exceeds 128 digits")
    return int(token)


def _value(spec: Any, value: Any, path: str) -> Any:
    # Model fields use one concrete type, optionally unioned with None and/or
    # Missing. Compare exact scalar types because bool is a subclass of int.
    origin = get_origin(spec)
    args = get_args(spec)
    if origin is UnionType:
        if value is MISSING and Missing in args:
            return MISSING
        if value is None and type(None) in args:
            return None
        spec = next((t for t in args if t not in (Missing, type(None))), None)
        origin = get_origin(spec)
        args = get_args(spec)

    if value is MISSING:
        raise StatusFormatError(f"Missing field {path}")
    if spec in (str, bool, int):
        if type(value) is spec:
            return value
        raise StatusFormatError(f"{path}: expected {spec.__name__}")
    if origin is tuple:
        if not isinstance(value, list):
            raise StatusFormatError(f"{path}: expected array")
        return tuple(
            _value(args[0], item, f"{path}[{i}]") for i, item in enumerate(value)
        )
    if origin is Mapping:
        if not isinstance(value, dict):
            raise StatusFormatError(f"{path}: expected object")
        # json.loads owns this dict; it is never exposed until the read-only
        # proxy is returned. The two map-valued fields have scalar values.
        for key, item in value.items():
            if type(item) is not args[1]:
                raise StatusFormatError(
                    f"{path}[{key[:80]!r}]: expected {args[1].__name__}"
                )
        return MappingProxyType(value)
    if isinstance(spec, type) and is_dataclass(spec):
        return _record(spec, value, path)
    raise StatusFormatError(f"{path}: expected null")


def _record(cls: type[_Record], document: Any, path: str, **values: Any) -> _Record:
    if not is_dataclass(cls):
        raise TypeError(f"Expected a report dataclass, got {cls}")
    if not isinstance(document, dict):
        raise StatusFormatError(f"{path}: expected object")
    for field in fields(cls):
        if field.name not in values:
            values[field.name] = _value(
                field.type, document.get(field.name, MISSING), f"{path}.{field.name}"
            )
    record = cls(**values)
    if isinstance(record, Event) and record.type != "unparseable":
        _require_fields(record, path, ("ts", "digest"))
    if isinstance(record, UpatchTree):
        state_fields = (
            "tree_id",
            "generation",
            "last_seq",
            "projection_root",
            "manifest_digest",
        )
        if record.state is MISSING:
            _require_fields(record, path, state_fields)
        elif any(getattr(record, name) is not MISSING for name in state_fields):
            raise StatusFormatError(
                f"{path}.state: null conflicts with tree state fields"
            )
    return record


def _require_fields(record: object, path: str, names: tuple[str, ...]) -> None:
    for name in names:
        if getattr(record, name) is MISSING:
            raise StatusFormatError(f"Missing field {path}.{name}")


def _bounded_document(payload: str | bytes) -> object:
    try:
        text = _bounded_text(payload)
        _check_structure(text)
        return json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
            parse_int=_bounded_int,
        )
    except StatusFormatError:
        raise
    except (ValueError, RecursionError) as exc:
        raise StatusFormatError(f"Invalid status JSON: {exc}") from exc


def _check_unicode(value: object) -> None:
    # Python's JSON decoder combines valid surrogate pairs but also accepts
    # isolated halves. Those cannot be represented losslessly in a Go string
    # of UTF-8 text. The structural preflight already bounded this traversal.
    if isinstance(value, str):
        if not value.isascii() and _SURROGATE.search(value):
            raise StatusFormatError("Status JSON contains an isolated surrogate")
    elif isinstance(value, list):
        for item in value:
            _check_unicode(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            _check_unicode(key)
            _check_unicode(item)


def parse_status_bounded(payload: str | bytes) -> StatusSummary:
    """Read the seven summary fields using the cross-language resource profile."""
    document = _bounded_document(payload)
    _check_unicode(document)
    return _read_summary(document, unsupported=UnsupportedSchemaError)


def parse_status_report(payload: str | bytes) -> StatusReport:
    """Read a complete schema-1 status report from JSON text or UTF-8 bytes.

    Additional fields are ignored. Arrays and maps in the result are read-only.
    Malformed documents and inputs exceeding the reader limits raise
    StatusFormatError. An unsupported integer schema raises UnsupportedSchemaError.
    """
    document = _bounded_document(payload)
    summary = _read_summary(document, unsupported=UnsupportedSchemaError)
    report = _record(StatusReport, document, "$", summary=summary)
    for name, keyring, role in (
        ("bpf_keyring", report.bpf_keyring, "primary"),
        ("dm_verity_keyring", report.dm_verity_keyring, "config"),
    ):
        for index, cert in enumerate(keyring.certs):
            _require_fields(cert, f"$.{name}.certs[{index}]", (role,))
    return report
