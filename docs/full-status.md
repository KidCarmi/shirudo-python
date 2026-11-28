# Inspect a full status report

Capture a report on a Shirudo host. Include optional blocks if your analysis
needs inventory or individual events. The inventory contains host identifiers.

```sh
shirudo status --json --include-system --include-eventlog > status.json
```

On the analysis machine, read at most one byte beyond the supported input
size. This also bounds memory used by the caller when a file is unexpectedly
large.

```python
from shirudo_python import (
    MAX_REPORT_BYTES, MISSING, StatusFormatError, UnsupportedSchemaError,
    parse_status_report,
)

with open("status.json", "rb") as stream:
    payload = stream.read(MAX_REPORT_BYTES + 1)

try:
    report = parse_status_report(payload)
except UnsupportedSchemaError as exc:
    raise SystemExit(f"This producer uses an unsupported schema: {exc}")
except StatusFormatError as exc:
    raise SystemExit(f"Cannot read the report: {exc}")

print(report.summary.host, report.summary.status)
for condition in report.conditions:
    print(condition.type, condition.status, condition.detail)
if report.system is not MISSING:
    print(report.system.architecture)
```

## Where to find a value

| Operator question | Fields on `StatusReport` |
| --- | --- |
| What did Shirudo conclude, and why? | `summary.status`, `summary.reason`, `conditions`, `lsm_attached` |
| What measurements did the producer report? | `tpm.reachable`, `tpm.register_bound`, `tpm.chain_matches_eventlog`, `tpm.eventlog`, `upatch_tree` |
| Which certificates and keys were present? | `certs`, `certs_revoked`, `certs_unvouched`, `certs_enrolled`, `bpf_keyring`, `dm_verity_keyring`, `signing_key_present` |
| Which configuration or upatch was active? | `config.activation_pending` when `config` is set, `upatches_loaded`, `assets` |
| What activity did the guards count? | `tamper_attempts`, `integrity_attempts`. Each available block has `total` and a read-only `counters` mapping keyed by producer names. |
| What system did the producer describe? | `system` when requested, including kernel information and its read-only `kernel_config` mapping |

The records are frozen dataclasses. Arrays are tuples. Nested model types
are importable from `shirudo_python.report`. The seven summary fields on
`report.summary` have the same values as `parse_status(payload)`.

## Missing, null and unfamiliar values

- `MISSING` means the wire key was absent where the contract permits
  omission. Examples include `system`, `tpm.eventlog.events`, and a
  historical producer's `integrity_attempts`.
- `None` represents an explicit JSON null. For example,
  `tpm.chain_matches_eventlog is None` means the producer did not supply a
  comparison result. `False` means it reported a negative result.
- A counter can be zero, unknown by name, or absent from the map. Use
  membership before accessing a counter when absence matters. Empty arrays,
  empty strings, and upstream inventory sentinels such as `-1` keep their
  original meanings.
- New verdicts, condition names and counter names survive as reported.
  Additional object members outside the model are ignored. Keep the source
  bytes if you need to inspect future fields.

## Input and trust boundaries

The full reader accepts one JSON string or UTF-8 byte string. It checks
required fields, exact JSON types and the representation of conditional
sections. An unsupported integer schema raises `UnsupportedSchemaError`, a
subclass of `StatusFormatError`. Invalid encoding, duplicate keys, invalid
JSON constants, structural errors and limit violations raise
`StatusFormatError`. Passing another Python input type raises `TypeError`.

Duplicate keys are rejected even inside inventory. The pinned producer
sorts kernel configuration entries before emitting them and can retain a
repeated name from a nonstandard kernel config. If that yields ambiguous
JSON, collect the default report to inspect the remaining sections.
[Upstream inventory implementation](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/util/sysinfo.c#L236-L320)

The full reader accepts up to 8 MiB of UTF-8, 64 levels of object/array
nesting, 262,144 opening containers plus commas outside strings, and 128
decimal digits per integer. These limits include ignored fields. The byte
cap follows the upstream output buffer. The other limits bound Python
allocation and conversion work and can reject unusually dense documents
within the producer's byte budget. The original summary API retains its
earlier input policy. Bound input before calling it on untrusted files.

Parsing establishes what the document says. The producer supplies the
verdict, certificate details, counters and measurement comparisons. Anyone
who can edit a saved file can edit those values. Use upstream attestation
and a trusted collection path when decisions depend on origin, integrity or
freshness. [Upstream attestation guide](https://docs.shirudo.dev/operate/run/attest.html)
