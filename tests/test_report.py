import json
import unittest
from collections.abc import Mapping
from dataclasses import FrozenInstanceError, fields, is_dataclass
from pathlib import Path

from shirudo_python import (
    MISSING,
    StatusFormatError,
    StatusReport,
    StatusSummary,
    UnsupportedSchemaError,
    parse_status,
    parse_status_report,
)


FIXTURES = Path(__file__).with_name("fixtures")
FULL = FIXTURES / "full-synthetic.json"
MAX_BYTES = 8 * 1024 * 1024


def owner_of(document, path):
    """Return the object containing the final key or index in a wire path."""
    for key in path[:-1]:
        document = document[key]
    return document


class FullReportTests(unittest.TestCase):
    def setUp(self):
        self.document = json.loads(FULL.read_bytes())

    def assert_frozen_projection(self, model, wire):
        """Compare every key in the fixture, including nested record and map values."""
        if isinstance(wire, dict):
            if isinstance(model, Mapping):
                self.assertEqual(dict(model), wire)
                with self.assertRaises(TypeError):
                    model["new"] = "altered"
                return
            self.assertTrue(is_dataclass(model), repr(model))
            for key, value in wire.items():
                with self.subTest(record=type(model).__name__, field=key):
                    self.assert_frozen_projection(getattr(model, key), value)
            key = next(iter(wire))
            with self.assertRaises(FrozenInstanceError):
                setattr(model, key, getattr(model, key))
        elif isinstance(wire, list):
            self.assertIsInstance(model, tuple)
            self.assertEqual(len(model), len(wire))
            for item, raw in zip(model, wire):
                self.assert_frozen_projection(item, raw)
        else:
            self.assertIs(type(model), type(wire))
            self.assertEqual(model, wire)

    def test_full_report_exposes_each_field_in_immutable_records(self):
        report = parse_status_report(FULL.read_bytes())
        self.assertIsInstance(report, StatusReport)
        summary_keys = {field.name for field in fields(StatusSummary)}
        summary = {key: self.document.pop(key) for key in summary_keys}
        self.assert_frozen_projection(report.summary, summary)
        self.assert_frozen_projection(report, self.document)
        self.assertIs(report.tpm.eventlog.events[0].ts, MISSING)
        self.assertIs(report.tpm.eventlog.events[0].digest, MISSING)
        self.assertIs(report.tpm.eventlog.events[1].upatch, MISSING)
        self.assertIs(report.bpf_keyring.certs[0].config, MISSING)
        self.assertIs(report.dm_verity_keyring.certs[0].primary, MISSING)
        self.assertIs(report.upatch_tree.state, MISSING)

    def test_unknown_fields_and_values_do_not_change_the_reported_verdict(self):
        self.document["status"] = "future-verdict"
        self.document["conditions"][0].update(type="FutureSignal", status="FUTURE")
        self.document["tpm"]["eventlog"]["events"][1]["type"] = "future-event"
        self.document["tamper_attempts"]["counters"]["FutureCounter"] = 3
        baseline = parse_status_report(json.dumps(self.document))
        for parent in (self.document, self.document["conditions"][0],
                       self.document["tpm"]["eventlog"]["events"][2]["upatch"]):
            parent["extension"] = {"nested": [0.5, None, False]}
        report = parse_status_report(json.dumps(self.document))
        self.assertEqual(report, baseline)
        self.assertEqual(report.summary.status, "future-verdict")
        self.assertEqual(report.conditions[0].type, "FutureSignal")
        self.assertEqual(report.conditions[0].status, "FUTURE")
        self.assertEqual(report.tpm.eventlog.events[1].type, "future-event")
        self.assertEqual(report.tamper_attempts.counters["FutureCounter"], 3)

    def test_missing_optionals_null_readings_and_empty_arrays_are_distinct(self):
        del self.document["system"]
        del self.document["integrity_attempts"]
        del self.document["tpm"]["eventlog"]["events"]
        self.document.update(config=None, tamper_attempts=None, upatches_loaded=[])
        self.document["upatch_tree"] = dict(
            configured=False, pending=False, state=None,
            eventlog_projection_root=None, eventlog_matches_state=False,
        )
        report = parse_status_report(json.dumps(self.document))
        self.assertIs(report.system, MISSING)
        self.assertIs(report.integrity_attempts, MISSING)
        self.assertIs(report.tpm.eventlog.events, MISSING)
        self.assertIsNone(report.config)
        self.assertIsNone(report.tamper_attempts)
        self.assertEqual(report.upatches_loaded, ())
        self.assertIsNone(report.upatch_tree.state)
        self.assertIs(report.upatch_tree.tree_id, MISSING)
        self.assertIs(report.upatch_tree.eventlog_matches_state, False)
        self.document["tpm"]["eventlog"]["events"] = []
        self.document["integrity_attempts"] = None
        second = parse_status_report(json.dumps(self.document))
        self.assertEqual(second.tpm.eventlog.events, ())
        self.assertIsNone(second.integrity_attempts)

    def test_incremental_fields_preserve_unreported_unavailable_and_zero(self):
        row = self.document["upatches_loaded"][0]
        del row["missed_runs"]
        del self.document["integrity_attempts"]
        historical = parse_status_report(json.dumps(self.document))
        self.assertIs(historical.upatches_loaded[0].missed_runs, MISSING)
        self.assertIs(historical.integrity_attempts, MISSING)

        row["missed_runs"] = None
        self.document["integrity_attempts"] = None
        unavailable = parse_status_report(json.dumps(self.document))
        self.assertIsNone(unavailable.upatches_loaded[0].missed_runs)
        self.assertIsNone(unavailable.integrity_attempts)

        row["missed_runs"] = 0
        self.document["integrity_attempts"] = {"total": 0, "counters": {"FixtureRead": 0}}
        counted = parse_status_report(json.dumps(self.document))
        self.assertEqual(counted.upatches_loaded[0].missed_runs, 0)
        self.assertEqual(counted.integrity_attempts.total, 0)
        self.assertEqual(counted.integrity_attempts.counters["FixtureRead"], 0)

    def test_rejects_incomplete_known_sections(self):
        required = [
            ("conditions",), ("lsm_attached",), ("keyring_mode",), ("keyring_serial",),
            ("cert_present",), ("certs_revoked",), ("certs_enrolled",), ("signing_key_present",),
            ("conditions", 0, "detail"), ("certs", 0, "fingerprint"),
            ("bpf_keyring", "certs", 0, "primary"), ("dm_verity_keyring", "certs", 0, "config"),
            ("bpf_keyring", "other_links", 0, "description"), ("upatches_loaded", 0, "n_maps"),
            ("assets", "eventlog_bytes"), ("tamper_attempts", "total"),
            ("integrity_attempts", "counters"), ("config", "root_hash"), ("system", "nproc"),
            ("tpm", "register_bound"), ("tpm", "eventlog", "bytes"),
            ("tpm", "eventlog", "events", 1, "digest"),
            ("tpm", "eventlog", "events", 2, "upatch", "name"), ("upatch_tree", "last_seq"),
        ]
        for path in required:
            with self.subTest(path=path):
                document = json.loads(FULL.read_bytes())
                del owner_of(document, path)[path[-1]]
                with self.assertRaises(StatusFormatError) as caught:
                    parse_status_report(json.dumps(document))
                self.assertIn(path[-1], str(caught.exception))

    def test_wrong_representations_in_nested_records_fail_with_field_context(self):
        invalid = [
            (("conditions",), {}), (("conditions", 0, "status"), True),
            (("bpf_keyring", "serial"), False), (("certs", 0, "primary"), 1),
            (("upatches_loaded", 0, "missed_runs"), 1.0), (("assets", "upatches"), []),
            (("integrity_attempts", "counters", "FixtureRead"), False),
            (("config", "activation_pending"), 0), (("system",), None),
            (("system", "kernel_config", "CONFIG_BPF"), 1),
            (("tpm", "chain_matches_eventlog"), "false"), (("tpm", "eventlog", "events"), None),
            (("upatch_tree", "eventlog_matches_state"), 0),
        ]
        for path, value in invalid:
            with self.subTest(path=path, value=value):
                document = json.loads(FULL.read_bytes())
                owner_of(document, path)[path[-1]] = value
                with self.assertRaises(StatusFormatError) as caught:
                    parse_status_report(json.dumps(document))
                self.assertIn(path[-1], str(caught.exception))

    def test_rejects_inconsistent_tree_alternatives(self):
        self.document["upatch_tree"]["state"] = None
        with self.assertRaises(StatusFormatError):
            parse_status_report(json.dumps(self.document))

    def test_unknown_integer_schema_is_distinct_from_malformed_schema(self):
        for value in (0, 2, -1):
            with self.subTest(schema=value), self.assertRaises(UnsupportedSchemaError):
                parse_status_report(json.dumps({"schema": value}))
        for value in (1.0, "1", True, None):
            with self.subTest(schema=value), self.assertRaises(StatusFormatError) as caught:
                parse_status_report(json.dumps({"schema": value}))
            self.assertNotIsInstance(caught.exception, UnsupportedSchemaError)
        self.assertTrue(issubclass(UnsupportedSchemaError, StatusFormatError))

    def test_strict_json_even_inside_unknown_fields(self):
        prefix = json.dumps(self.document)[:-1] + ', "extra": '
        for raw in ('{"a":0,"a":1}', "NaN", "Infinity", "-Infinity", "1,"):
            with self.subTest(raw=raw), self.assertRaises(StatusFormatError):
                parse_status_report(prefix + raw + "}")
        for raw in (b"\xff", b"\x00{\x00}", "null", "[]", FULL.read_text() + "{}"):
            with self.subTest(payload=str(raw)[:30]), self.assertRaises(StatusFormatError):
                parse_status_report(raw)
        with self.assertRaises(TypeError):
            parse_status_report(self.document)

    def test_size_limit_measures_utf8_bytes_for_both_input_types(self):
        self.document["extra"] = "é"
        encoded = json.dumps(self.document, ensure_ascii=False).encode("utf-8")
        exact = encoded + b" " * (MAX_BYTES - len(encoded))
        for value in (exact, exact.decode("utf-8")):
            with self.subTest(payload_type=type(value).__name__):
                self.assertEqual(parse_status_report(value).summary.host, "fixture")
                extra = " " if isinstance(value, str) else b" "
                with self.assertRaises(StatusFormatError):
                    parse_status_report(value + extra)

    def test_rejects_deep_and_wide_valid_json_even_in_unknown_fields(self):
        prefix = json.dumps(self.document)[:-1] + ', "extra": '
        for extension in ("[" * 100 + "null" + "]" * 100, "[0" + ",0" * 300000 + "]"):
            with self.subTest(length=len(extension)), self.assertRaises(StatusFormatError):
                parse_status_report(prefix + extension + "}")
        # Brackets, commas and escaped quotes inside a JSON string are ordinary text.
        self.document["extra"] = '[,"]\\' * 300000
        self.assertEqual(parse_status_report(json.dumps(self.document)).summary.host, "fixture")

    def test_large_decimal_integers_have_a_runtime_independent_limit(self):
        prefix = json.dumps(self.document)[:-1] + ', "extra": '
        for sign in ("", "-"):
            with self.subTest(sign=sign):
                accepted = prefix + sign + "9" * 128 + "}"
                self.assertEqual(parse_status_report(accepted).summary.host, "fixture")
                with self.assertRaises(StatusFormatError):
                    parse_status_report(prefix + sign + "9" * 129 + "}")

    def test_full_and_summary_entry_points_retain_distinct_contracts(self):
        self.assertEqual(parse_status_report(FULL.read_bytes()).summary, parse_status(FULL.read_bytes()))
        excerpt = (FIXTURES / "target-ok.json").read_bytes()
        self.assertEqual(parse_status(excerpt).status, "ok")
        with self.assertRaises(StatusFormatError):
            parse_status_report(excerpt)
        self.document["conditions"] = "invalid full section"
        self.assertEqual(parse_status(json.dumps(self.document)).status, "degraded")
        self.document["schema"] = 2
        with self.assertRaises(StatusFormatError) as caught:
            parse_status(json.dumps(self.document))
        self.assertIs(type(caught.exception), StatusFormatError)
