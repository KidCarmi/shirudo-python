import json
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path

from shirudo_python import StatusFormatError, StatusSummary, parse_status


FIXTURE = Path(__file__).with_name("fixtures") / "target-ok.json"
VERSION_ID = "4fa8b7bf5cee1eba4f581b5a692c51a3fc61adad98820b277ffa1ce803cc988c"


class ParseStatusTests(unittest.TestCase):
    def setUp(self):
        self.document = json.loads(FIXTURE.read_bytes())

    def test_reads_summary_from_text_and_utf8_bytes(self):
        expected = StatusSummary(
            schema=1, version_id=VERSION_ID, host="edge-07", status="ok",
            is_target=True, is_operator=False, reason=None,
        )
        for payload in (FIXTURE.read_text(encoding="utf-8"), FIXTURE.read_bytes()):
            with self.subTest(input_type=type(payload).__name__):
                self.assertEqual(parse_status(payload), expected)

    def test_summary_is_immutable(self):
        summary = parse_status(FIXTURE.read_bytes())
        with self.assertRaises(FrozenInstanceError):
            summary.status = "altered"

    def test_roles_and_verdict_are_read_independently(self):
        for target, operator in ((True, False), (False, True), (True, True), (False, False)):
            with self.subTest(target=target, operator=operator):
                report = dict(self.document, is_target=target, is_operator=operator,
                              status="lsm-off", reason="LSM not attached, enforcement off")
                summary = parse_status(json.dumps(report))
                self.assertIs(summary.is_target, target)
                self.assertIs(summary.is_operator, operator)
                self.assertEqual(summary.status, "lsm-off")
                self.assertEqual(summary.reason, report["reason"])

    def test_additive_fields_and_unfamiliar_verdicts(self):
        self.document.update(status="pending-review", reason="operator review",
                             extension={"nested": [False, 3, None]})
        summary = parse_status(json.dumps(self.document))
        self.assertEqual((summary.status, summary.reason), ("pending-review", "operator review"))

    def test_preserves_unicode_host_in_utf8_report(self):
        self.document["host"] = "nœud-\ufffd"
        payload = json.dumps(self.document, ensure_ascii=False).encode("utf-8")
        self.assertEqual(parse_status(payload).host, self.document["host"])

    def test_requires_each_summary_field(self):
        for field in ("schema", "version_id", "host", "status", "is_target", "is_operator", "reason"):
            with self.subTest(field=field):
                report = self.document.copy()
                del report[field]
                with self.assertRaises(StatusFormatError):
                    parse_status(json.dumps(report))

    def test_rejects_unsupported_schema_and_wrong_field_types(self):
        invalid = {
            "schema": [True, 1.0, 0, 2, "1", None],
            "version_id": [42, None],
            "host": [False, []],
            "status": [0, None],
            "is_target": [1, "true"],
            "is_operator": [0, None],
            "reason": [False, {}],
        }
        for field, values in invalid.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    report = {**self.document, field: value}
                    with self.assertRaises(StatusFormatError):
                        parse_status(json.dumps(report))

    def test_rejects_invalid_input_documents(self):
        valid = json.dumps(self.document)
        invalid = ["", "[]", '"text"', "null", "{", valid + valid, b"\xff",
                   valid.encode("utf-16")]
        for payload in invalid:
            with self.subTest(payload=repr(payload)[:40]):
                with self.assertRaises(StatusFormatError):
                    parse_status(payload)

    def test_rejects_duplicate_names_and_non_json_numbers(self):
        valid = json.dumps(self.document)
        for extra in ('"status": "tampered"', '"extra": {"a": 1, "a": 2}',
                      '"extra": NaN', '"extra": Infinity', '"extra": -Infinity'):
            with self.subTest(extra=extra):
                with self.assertRaises(StatusFormatError):
                    parse_status(valid[:-1] + ", " + extra + "}")

    def test_unsupported_input_type(self):
        with self.assertRaises(TypeError):
            parse_status(self.document)
