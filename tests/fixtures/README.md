# Status fixture

`target-ok.json` is a synthetic excerpt of a schema-1 target report.
The host and version ID are invented. The excerpt exercises the summary
fields alongside nested data a collector can ignore.

The field names, types, role flags and nullable reason follow the status
producer and format reference at upstream commit
`dbdb125edbdf2cc83344669cd50f8c07d723668a`.
[Status producer](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/builtin-status.c#L1815-L1826)
and [format reference](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/Documentation/reference/formats/status-json.rst).
