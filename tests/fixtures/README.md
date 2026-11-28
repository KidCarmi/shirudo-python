# Status fixture

`target-ok.json` is a synthetic excerpt of a schema-1 target report.
The host and version ID are invented. The excerpt exercises the summary
fields alongside nested data a collector can ignore.

The field names, types, role flags and nullable reason follow the status
producer and format reference at upstream commit
`dbdb125edbdf2cc83344669cd50f8c07d723668a`.
[Status producer](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/builtin-status.c#L1815-L1826)
and [format reference](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/Documentation/reference/formats/status-json.rst).

`full-synthetic.json` is a hand-written input for field-level tests of the
full parser. It includes both keyring certificate roles, unavailable readings,
system inventory, three event shapes and a populated upatch tree. Digest and
time strings are short placeholders so field-level failures are easy to read.
The parser preserves these values as reported. The role, event and tree
variants follow the pinned emitter.
[Event projection](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/builtin-status.c#L241-L265),
[keyring certificate fields](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/builtin-status.c#L1040-L1073),
and [tree state](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/util/bpm_tree_state.c#L925-L956).
