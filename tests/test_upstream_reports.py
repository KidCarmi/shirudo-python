"""Regression tests for the archived output of the upstream executable."""

import unittest
from pathlib import Path

from shirudo_python import MISSING, parse_status, parse_status_report


CAPTURES = Path(__file__).with_name("fixtures") / "upstream"


class UpstreamReportTests(unittest.TestCase):
    def test_uninitialized_host(self):
        payload = (CAPTURES / "uninitialized.json").read_bytes()
        report = parse_status_report(payload)
        self.assertEqual(report.summary, parse_status(payload))
        self.assertEqual(report.summary.host, "sdk-uninitialized")
        self.assertFalse(report.summary.is_target)
        self.assertFalse(report.summary.is_operator)
        self.assertEqual(report.summary.status, "lsm-off")
        self.assertEqual(report.summary.reason, "LSM not attached, enforcement off")
        self.assertEqual(len(report.conditions), 7)
        conditions = {condition.type: condition.status for condition in report.conditions}
        self.assertEqual(conditions["LsmAttached"], "ALERT")
        self.assertEqual(conditions["TpmMeasured"], "WARN")
        self.assertEqual(report.keyring_mode, "none")
        self.assertIsNone(report.bpf_keyring.serial)
        self.assertEqual(report.dm_verity_keyring.certs, ())
        self.assertIsNone(report.assets.upatches)
        self.assertEqual(report.upatches_loaded, ())
        self.assertIsNone(report.tamper_attempts)
        self.assertIsNone(report.integrity_attempts)
        self.assertIsNone(report.config)
        self.assertIsNone(report.tpm.chain_matches_eventlog)
        self.assertIs(report.tpm.eventlog.events, MISSING)
        self.assertIsNone(report.upatch_tree.state)
        self.assertIs(report.system, MISSING)

    def test_operator_key_generation_sets_both_roles_on_an_uninitialized_host(self):
        payload = (CAPTURES / "operator.json").read_bytes()
        report = parse_status_report(payload)
        self.assertEqual(report.summary, parse_status(payload))
        self.assertEqual(report.summary.host, "sdk-operator")
        self.assertTrue(report.summary.is_operator)
        self.assertTrue(report.summary.is_target)
        self.assertTrue(report.signing_key_present)
        self.assertTrue(report.assets.signing_key)
        self.assertTrue(report.cert_present)
        self.assertFalse(report.lsm_attached)
        self.assertEqual(report.summary.status, "lsm-off")
        cert, = report.certs
        keyring_cert, = report.bpf_keyring.certs
        self.assertTrue(cert.primary)
        self.assertEqual(cert.sha256, keyring_cert.sha256)
        self.assertEqual(cert.fingerprint, keyring_cert.fingerprint)
        self.assertEqual(keyring_cert.subject, "CN=shirudo")
        self.assertIsNone(keyring_cert.key_serial)
        self.assertFalse(report.bpf_keyring.present)
