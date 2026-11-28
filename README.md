# shirudo-python

[![CI](https://github.com/KidCarmi/shirudo-python/actions/workflows/ci.yml/badge.svg)](https://github.com/KidCarmi/shirudo-python/actions/workflows/ci.yml)

Read a saved `shirudo status --json` report in Python. The library returns the
host, build ID, roles, and verdict that Shirudo recorded. It runs offline with
the Python standard library, including on machines without Shirudo installed.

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

Try the bundled example from the repository root.

```python
from pathlib import Path
from shirudo_python import parse_status

report = parse_status(Path("tests/fixtures/target-ok.json").read_bytes())
print(report.host, report.status)  # edge-07 ok
```

To use a real report, capture it on a Shirudo host with
`shirudo status --json > status.json`, then read that file in the same way.
The verdict comes from the report's producer. Use upstream attestation tooling
when you need to establish the state of a remote host.

## Documentation and development

- [Status API](docs/status.md) covers the fields, accepted inputs and errors.
- [Initial design decision](docs/decisions/0001-offline-status-summary.md) records the compatibility baseline and scope.
- [Contributing](CONTRIBUTING.md) explains how to run the offline tests and propose changes.
- [BSD 2-Clause license](LICENSE) covers this project.
