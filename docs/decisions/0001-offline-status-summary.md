# 0001. Read saved status reports

Accepted on 2026-11-28.

## Context

An operator may need to read reports from many targets on a workstation.
Shirudo already computes the verdict and emits it in a versioned JSON
document. The process exit code alone cannot tell the operator which verdict
Shirudo reported. [Upstream status format](https://github.com/shirudo-dev/shirudo/blob/dbdb125edbdf2cc83344669cd50f8c07d723668a/Documentation/reference/formats/status-json.rst)

## Decision

Start with a Python function that accepts a saved report and returns its
schema version, build ID, hostname, role flags, verdict and reason. The
caller handles collection and storage. Shirudo owns verdict calculation and
attestation. Keep the upstream field names so users can compare a summary
directly with the original report.

Require the seven fields the function consumes and accept additional fields
in schema 1. An unknown schema version requires a compatibility review.
Document the upstream revision used for each format decision and test
changes against local fixtures.

## Consequences

Developers can reproduce parser tests without a running target, a TPM,
privileged access or a network connection. The summary omits diagnostic
detail, so consumers that need per-condition or per-upatch data must
retain the source report.

The small interface and BSD-2-Clause license give upstream maintainers a
bounded change to evaluate if they choose to adopt it. Track proposed
extensions in public issues or pull requests with the corresponding
upstream reference, compatibility impact and a test case.
