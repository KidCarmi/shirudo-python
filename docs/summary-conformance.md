# Shared status-summary profile

`parse_status_bounded(payload)` reads the same seven fields as
`parse_status(payload)` and returns the same `StatusSummary`. Choose the
bounded entry point when a collector handles untrusted input or exchanges
reports with the [community Go SDK](https://github.com/culvert-labs/shirudo-go).
The original parser retains its existing acceptance and error behavior.

The profile accepts one UTF-8 schema-1 JSON object. Consumed names are
case-sensitive, all seven summary fields are required, and additional
members are allowed. Duplicate decoded names anywhere and isolated UTF-16
surrogate escapes are invalid. Valid paired escapes represent the same
Unicode character in both languages. The reason can be null or a string,
including an empty string. Verdicts are open-ended strings.

| Shared outcome | Python | Go `errors.Is` target (package `status`) |
| --- | --- | --- |
| Invalid syntax, encoding or consumed field | `StatusFormatError` | `ErrInvalidReport` |
| Unsupported integer schema | `UnsupportedSchemaError` | `ErrUnsupportedSchema` |
| Resource budget exceeded | `StatusLimitError` | `ErrLimit` |

The last two Python errors subclass `StatusFormatError`. Check them first.
The profile limits are 8 MiB of UTF-8, depth 64 (root counts), 262,144
opening containers plus commas outside strings, and 128 digits per integer.
The limits apply to unknown fields too. Inputs with multiple independent
faults can fail on the first fault detected by either implementation.

The Python repository maintains the language-neutral vectors and six
unaltered producer captures. The Go repository vendors them at a recorded
Python commit so both suites can run offline. To update compatibility,
change the vectors with their expected outcomes here, then update the pinned
copy and run both suites. [Vectors](../tests/fixtures/summary-v1.json) ·
[Producer evidence](evidence.md)
