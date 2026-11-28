"""Replay the same bounded summary vectors used by the Go SDK."""

import hashlib
import json
import unittest
from dataclasses import asdict
from pathlib import Path

from shirudo_python import (
    MAX_REPORT_BYTES,
    StatusFormatError,
    StatusLimitError,
    UnsupportedSchemaError,
    parse_status,
    parse_status_bounded,
)


FIXTURES = Path(__file__).with_name("fixtures")


class SummaryConformanceTests(unittest.TestCase):
    def test_shared_vectors(self):
        manifest = json.loads((FIXTURES / "summary-v1.json").read_bytes())
        self.assertEqual(manifest["profile"], "shirudo-status-summary-v1")
        errors = {
            "invalid": StatusFormatError,
            "unsupported_schema": UnsupportedSchemaError,
            "limit": StatusLimitError,
        }
        for case in manifest["cases"]:
            with self.subTest(case=case["name"]):
                if "file" in case:
                    payload = (FIXTURES / case["file"]).read_bytes()
                    self.assertEqual(hashlib.sha256(payload).hexdigest(), case["sha256"])
                elif "hex" in case:
                    payload = bytes.fromhex(case["hex"])
                else:
                    payload = case["text"].encode()
                if "want" in case:
                    self.assertEqual(asdict(parse_status_bounded(payload)), case["want"])
                    self.assertEqual(parse_status_bounded(payload), parse_status(payload))
                else:
                    expected = errors[case["error"]]
                    with self.assertRaises(expected) as caught:
                        parse_status_bounded(payload)
                    self.assertIs(type(caught.exception), expected)

    def test_bounded_summary_limits_also_apply_to_ignored_values(self):
        for data in (b" " * (MAX_REPORT_BYTES + 1), b"[0" + b",0" * 262144 + b"]"):
            with self.subTest(size=len(data)), self.assertRaises(StatusLimitError):
                parse_status_bounded(data)
