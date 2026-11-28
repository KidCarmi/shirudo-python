# 0002. Read the full report at a pinned producer revision

## Operator use case

A saved report can explain why a host received a particular verdict. A
support tool should be able to show the condition detail, the keyring
Shirudo inspected, or the reported measurement state without installing
Shirudo on the analyst's workstation.

Keep `parse_status()` for callers that have only the seven summary fields.
Add `parse_status_report()` for consumers of the full CLI document. Both
use the standard library. The full model keeps upstream field names and
order within arrays. Each call owns its immutable result.

## Compatibility baseline

The baseline is upstream `dbdb125edbdf2cc83344669cd50f8c07d723668a`.
`schema: 1` alone does not identify a producer revision. When updating
the baseline, compare the writer, the reference, branch-specific tests and
captures. Record the new SHA and keep previous evidence for regression tests.

| Surface | Implementation detail that affects a reader |
| --- | --- |
| Verdicts and conditions | Preserve the verdict, reason, condition strings, detail and order even when the reader has never seen their values. [Producer](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/builtin-status.c#L1560-L1583) |
| Keyrings | The BPF ring emits a `primary` flag, while the dm-verity ring emits `config`. Unreadable certificate details and absent key links have nullable fields. [Writer](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/builtin-status.c#L1027-L1094) · [upstream VM assertions](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/testing/functional/tamperproof/t6140-status-keyrings.sh) |
| Event log | An unreadable record can produce a row containing just `type`. Optional details depend on the record. Keep the order and represent omissions. [Writer](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/builtin-status.c#L245-L278) · [upstream tests](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/testing/functional/tpm/t4007-status-eventlog.sh) |
| Upatches and counters | `missed_runs` and `integrity_attempts` were added within schema 1. Preserve absence, null, and reported counts separately. [Upatch change](https://github.com/shirudo-dev/shirudo/commit/602fa0c724886f7b609bfbad7fe216ddf5d8a11e) · [counter change](https://github.com/shirudo-dev/shirudo/commit/64692cd4a908e93ad86c205c365cbde84750122c) |
| Inventory and tree | Inventory has producer-defined sentinels such as `-1` and empty text. A readable tree has individual state fields. Its unavailable form has a null `state`. [System writer](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/util/sysinfo.c) · [tree writer](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/util/bpm_tree_state.c) |

The full reader consumes recognized fields and tolerates additive keys.
Keep original capture bytes for audit or reprocessing. Unknown integer
schema versions require an explicit compatibility review. The parser
validates representation. Evidence collection, access control, attestation
and operational policy remain responsibilities of the caller and Shirudo.

## Existing upstream work and ownership

Upstream's Python jobs transform backend inputs into ClickHouse rows.
Its end-to-end helpers read observability snapshots, and its keepalive
tool regenerates test fixtures. The status CLI emits a distinct document.
This package reads that document offline. It does not reproduce ingestion,
fixture generation or the CLI's evaluation rules.
[Backend jobs](https://github.com/shirudo-dev/shirudo/tree/dbdb125edbdf2cc83344669cd50f8c07d723668a/tools/backend/jobs) ·
[snapshot reader](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/testing/end2end/snapshots.py) ·
[keepalive fixtures](https://github.com/shirudo-dev/shirudo/tree/dbdb125edbdf2cc83344669cd50f8c07d723668a/testing/fixtures/keepalive).

On November 28, 2026, the public organization listed `shirudo` and
`shirudo.dev`. The source tree, public milestones, and issue and PR searches
for “Python SDK”, “Python bindings” and “Python client” did not identify a
published SDK plan. Upstream documents architecture work and has an open
discussion of status-table test coverage. These are point-in-time findings.
The maintainers can clarify any unannounced or differently named work.
[Public repositories](https://github.com/orgs/shirudo-dev/repositories) ·
[milestones](https://github.com/shirudo-dev/shirudo/milestones) ·
[architecture work](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/Documentation/contribute/arch-support.rst) ·
[status-table issue](https://github.com/shirudo-dev/shirudo/issues/255).
