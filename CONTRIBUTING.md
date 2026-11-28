# Contributing

Use an issue or pull request in this repository to report a bug, propose a
feature, or discuss a compatibility change. Include the upstream revision
when reporting a difference in output. Use a synthetic or redacted report
when sharing host data.

## Run the tests

From the repository root, run the following command with Python 3.10 or newer.
The suite uses the standard library and checked-in fixtures. It runs offline
without a Shirudo installation or a TPM.

```sh
python -m unittest discover -s tests -v
```

GitHub Actions also builds the distribution, installs the wheel and runs the
suite against that installation outside the checkout on Linux, Windows
and macOS. Linux covers each supported Python minor. The Python 3.12
Linux job also checks package annotations with
`python -m mypy --strict --python-version 3.10 shirudo_python` using
`mypy==1.19.1` as a development tool.

The source distribution includes the offline fixtures and reproduction
scripts. CI extracts that archive and runs its tests. Use the
[capture guide](docs/evidence.md) to reproduce producer output in a disposable
environment. Label hand-built inputs as synthetic and record the source
revision, capture command and byte digest for genuine reports.

## Propose a change

Describe the use case and include a test for the behavior. For format changes,
link the upstream producer or specification at a commit and document how
older reports behave. Record decisions about public APIs, dependencies and
compatibility in `docs/decisions/`. Keep changes small enough that upstream
maintainers can review them independently.
