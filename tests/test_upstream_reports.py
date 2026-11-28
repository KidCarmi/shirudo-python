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

    def test_initialized_target_with_and_without_inventory(self):
        boot = parse_status_report((CAPTURES / "target-boot.json").read_bytes())
        payload = (CAPTURES / "target-inventory.json").read_bytes()
        inventory = parse_status_report(payload)
        self.assertEqual(inventory.summary, parse_status(payload))
        self.assertEqual(inventory.summary, boot.summary)
        self.assertEqual(boot.summary.status, "ok")
        self.assertTrue(boot.summary.is_target)
        self.assertFalse(boot.summary.is_operator)
        self.assertTrue(boot.lsm_attached)
        self.assertTrue(boot.bpf_keyring.serial_matches)
        self.assertTrue(boot.dm_verity_keyring.serial_matches)
        self.assertGreater(boot.tamper_attempts.total, 0)
        self.assertEqual(boot.integrity_attempts.counters["ModuleSignature"], 0)
        self.assertFalse(boot.config.activation_pending)
        self.assertTrue(boot.tpm.register_bound)
        self.assertTrue(boot.tpm.register_anchored)
        self.assertTrue(boot.tpm.chain_matches_eventlog)
        self.assertIs(boot.system, MISSING)
        self.assertIs(boot.tpm.eventlog.events, MISSING)
        self.assertEqual(inventory.system.hostname, inventory.summary.host)
        self.assertEqual(inventory.system.kernel_config["CONFIG_BPF"], "y")
        self.assertEqual(inventory.tpm.chain, boot.tpm.chain)
        init, = inventory.tpm.eventlog.events
        self.assertEqual(init.type, "init")
        self.assertIsInstance(init.set_digest, str)
        self.assertIs(init.upatch, MISSING)

    def test_signed_upatch_lifecycle_in_one_target_boot(self):
        def read(stage):
            payload = (CAPTURES / f"target-{stage}.json").read_bytes()
            report = parse_status_report(payload)
            self.assertEqual(report.summary, parse_status(payload))
            return report

        before, loaded, unloaded = (read(stage) for stage in ("inventory", "loaded", "unloaded"))
        self.assertEqual(before.summary, loaded.summary)
        self.assertEqual(loaded.summary, unloaded.summary)
        self.assertEqual(before.upatches_loaded, ())
        row, = loaded.upatches_loaded
        self.assertEqual((row.name, row.location, row.status), ("basic", "fentry/do_nanosleep", "success"))
        self.assertEqual(row.missed_runs, 0)
        self.assertEqual(unloaded.upatches_loaded, ())
        self.assertEqual(loaded.assets.upatches, 1)
        self.assertEqual(unloaded.assets.upatches, 0)
        load_events = loaded.tpm.eventlog.events
        unload_events = unloaded.tpm.eventlog.events
        self.assertEqual(load_events[:-1], before.tpm.eventlog.events)
        self.assertEqual(unload_events[:-1], load_events)
        self.assertEqual([e.type for e in unload_events], ["init", "upatch_load", "upatch_unload"])
        for event in (load_events[-1], unload_events[-1]):
            self.assertEqual(event.upatch.name, row.name)
            self.assertEqual(event.upatch.payload_sha256, row.payload_sha256)
        self.assertNotEqual(before.tpm.chain, loaded.tpm.chain)
        self.assertNotEqual(loaded.tpm.chain, unloaded.tpm.chain)
        self.assertTrue(unloaded.tpm.chain_matches_eventlog)
