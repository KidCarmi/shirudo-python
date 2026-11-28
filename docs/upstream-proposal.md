# Proposal for upstream discussion

The compatibility request was submitted on November 28, 2026.
[Upstream issue #389](https://github.com/shirudo-dev/shirudo/issues/389)

## Request

Could Shirudo document which parts of `status --json` an offline consumer
may rely on within a schema version, and whether a Python reader is already
planned? For example, collectors need to know when a missing value means
the producer predates a field, when a flag was omitted, and when the
producer explicitly reported null.

## Operator problem and existing work

A support workstation can receive a status file from a machine it cannot
query. The operator needs the original verdict and its diagnostic context.
Individual scripts otherwise have to understand two keyring layouts,
conditional event records, and fields that arrived after schema 1 shipped.
For example, a zero missed-run count, an unavailable count and an older
upatch row without that field answer three different questions.

The independent BSD-2-Clause reader exposes a seven-field summary and a full
immutable report. It consumes the CLI document offline and preserves
producer-reported roles, unknown verdicts and counters. Collection, signed
evidence verification and verdict calculation belong to Shirudo. The reader
has no runtime dependencies. [Implementation](https://github.com/KidCarmi/shirudo-python/pull/3)

## Verification

Six byte-preserved outputs come from upstream
`dbdb125edbdf2cc83344669cd50f8c07d723668a`. The package produced
`lsm-off` before initialization and again after key generation, when it
reported both role flags as true. The official x86-64 VM with a software
TPM produced four `ok` reports. Its signed no-op upatch appeared in the
loaded set and disappeared after unload, while both transitions remained
in the event log. The full reader and the existing summary reader agree on
the summary of every capture. Synthetic tests exercise malformed documents,
unknown verdicts and historical field omissions. [Evidence and reproduction](evidence.md)

## Maintenance and possible adoption

The downstream project can keep ownership of releases and support. Each
compatibility update should cite the producer commit, compare its writers
and tests, and replay saved reports before changing the model. If upstream
already has a preferred interface, aligning the reader with that work would
avoid a second contract. If maintainers find value in shared fixtures, a
small upstream contribution could cover the report shapes first. Moving
the library itself would be a separate decision for the maintainers.
