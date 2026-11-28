# Reading a Shirudo status report

On a target with Shirudo installed, save its status report.

```sh
shirudo status --json > status.json
```

Read the saved report on any machine with the Python package installed.

```python
from pathlib import Path

from shirudo_python import StatusFormatError, parse_status

try:
    report = parse_status(Path("status.json").read_bytes())
except StatusFormatError as exc:
    raise SystemExit(f"Invalid Shirudo report: {exc}")

print(report.host, report.status)
if report.reason is not None:
    print(report.reason)
```

The command can exit successfully even when the verdict is `tampered`. Read
`report.status` for the verdict and `report.reason` for the explanation
provided by the target. The upstream reference describes how to interpret
conditions and respond to each verdict. [Operator guide](https://docs.shirudo.dev/operate/run/read-status.html)

## Fields

The summary reads these top-level fields from a schema-1 JSON object.

| Field | JSON type | Meaning |
| --- | --- | --- |
| `schema` | integer | Status document format version, currently `1`. |
| `version_id` | string | Build identifier reported by the Shirudo binary. |
| `host` | string | Hostname reported by the target or operator. |
| `is_target` | boolean | Shirudo found local target state. |
| `is_operator` | boolean | Shirudo found the operator signing key. |
| `status` | string | Verdict calculated by Shirudo. |
| `reason` | string or null | Explanation supplied with the verdict. Upstream emits `null` for `ok`. |

Both role flags are independent. A report must contain all seven fields,
including the `reason` key when its value is `null`. The parser reads only
the summary fields. It accepts additional upstream fields, including optional
system inventory. Keep the original JSON if you need the full conditions,
counter values or loaded upatches.

`parse_status(payload)` accepts a JSON string or UTF-8 bytes and returns a
frozen `StatusSummary`. It raises `StatusFormatError` for invalid encoding,
malformed JSON, duplicate keys, non-standard constants such as `NaN`,
unsupported schemas, or missing or mistyped summary fields. Passing another
Python type raises `TypeError`. Schema-1 verdict strings are returned
verbatim, including values introduced after the reference revision.

## Compatibility and trust

The compatibility reference is the upstream schema and worked example at
commit `dbdb125edbdf2cc83344669cd50f8c07d723668a`. Its documented verdicts
are `ok`, `degraded`, `init-pending`, `reboot-pending`, `lsm-off` and
`tampered`. [Pinned format reference](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/Documentation/reference/formats/status-json.rst)

Treat each value as a statement by the report producer. An edited report can
still be valid JSON and match the schema. Use Shirudo's attestation workflow
when the origin and integrity of evidence matter. [Upstream attestation guide](https://docs.shirudo.dev/operate/run/attest.html)
