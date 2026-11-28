# shirudo-python

[![CI](https://github.com/KidCarmi/shirudo-python/actions/workflows/ci.yml/badge.svg)](https://github.com/KidCarmi/shirudo-python/actions/workflows/ci.yml)

Read a saved `shirudo status --json` report in Python. Use `parse_status()`
for the host and verdict, or `parse_status_report()` to inspect the diagnostic
conditions, measurement state, keyrings, counters and loaded upatches that
explain the verdict. Both run offline with the Python standard library.

This is an independent, unofficial community extension of [Shirudo](https://github.com/shirudo-dev/shirudo).
Development takes place in public here. The small API and documented upstream
format make individual changes easy for upstream maintainers to evaluate for adoption.

## Try it

From a checkout, install with Python 3.10 or newer in your virtual environment.

```sh
git clone https://github.com/KidCarmi/shirudo-python.git
cd shirudo-python
python -m pip install .
```

Inspect the report captured after loading a signed test upatch in the official
VM. Run this example from the repository root.

```python
from pathlib import Path
from shirudo_python import parse_status_report

report = parse_status_report(Path("tests/fixtures/upstream/target-loaded.json").read_bytes())
print(report.summary.status)                         # ok
print([patch.name for patch in report.upatches_loaded])  # ['basic']
```

To use a real report, capture it on a Shirudo host with
`shirudo status --json > status.json`, then read that file in the same way.
The verdict comes from the report's producer. Use upstream attestation tooling
when you need to establish the state of a remote host.

## Documentation and development

- [Status API](docs/status.md) covers the fields, accepted inputs and errors.
- [Shared summary profile](docs/summary-conformance.md) documents bounded summary parsing and the Python/Go conformance vectors.
- [Full report guide](docs/full-status.md) shows how to inspect a report and distinguish omitted fields from null values.
- [Full report compatibility decision](docs/decisions/0002-full-status-report.md) maps the model to the upstream producer, tests and format history.
- [Capture evidence](docs/evidence.md) records the upstream revision, official VM workflow, report hashes and limits of the observations.
- [Upstream proposal](docs/upstream-proposal.md) describes the operator use case, maintenance strategy and possible adoption paths.
- [Initial design decision](docs/decisions/0001-offline-status-summary.md) records the compatibility baseline and scope.
- [Contributing](CONTRIBUTING.md) explains how to run the offline tests and propose changes.
- [BSD 2-Clause license](LICENSE) covers this project.
