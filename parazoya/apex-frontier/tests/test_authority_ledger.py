import copy
import unittest

from apex_frontier.authority import AuthorityService
from apex_frontier.ledger import EvidenceLedger, verify_evidence_chain
from apex_frontier.timeline import EventTimeline


class AuthorityTests(unittest.TestCase):
    def setUp(self):
        self.service = AuthorityService(b"test-authority-key-1234")
        self.envelope = self.service.issue("mission", "alpha", "observe", 0, 100, 5, 2)

    def test_valid_envelope(self):
        self.assertTrue(self.service.verify(self.envelope, "mission", "alpha", "observe", 1, 5, 2)["allowed"])

    def test_tampering_and_identity_mismatch_are_denied(self):
        changed = copy.deepcopy(self.envelope)
        changed["action"] = "transmit"
        result = self.service.verify(changed, "mission", "alpha", "observe", 1, 5, 2)
        self.assertFalse(result["allowed"])
        self.assertIn("invalid_envelope_signature", result["reasons"])
        self.assertFalse(self.service.verify(self.envelope, "other", "alpha", "observe", 1)["allowed"])
        self.assertFalse(self.service.verify(self.envelope, "mission", "beta", "observe", 1)["allowed"])

    def test_epoch_expiry_resources_and_revocation(self):
        self.service.rotate()
        self.assertIn("obsolete_or_future_authority_epoch", self.service.verify(self.envelope, "mission", "alpha", "observe", 1)["reasons"])
        self.assertIn("authority_expired", self.service.verify(self.envelope, "mission", "alpha", "observe", 101)["reasons"])
        self.assertIn("resource_envelope_exceeded", self.service.verify(self.envelope, "mission", "alpha", "observe", 1, 6, 2)["reasons"])
        self.service.revoke("alpha")
        self.assertIn("agent_revoked", self.service.verify(self.envelope, "mission", "alpha", "observe", 1)["reasons"])


class LedgerTests(unittest.TestCase):
    def test_chain_and_timeline_verification(self):
        ledger = EvidenceLedger()
        ledger.append("sensor", "sensor.status", "nominal")
        ledger.append("task", "task.result", {"ok": True})
        self.assertTrue(ledger.verify_chain()["valid"])
        timeline = EventTimeline()
        timeline.append(0, "start", "alpha", "VERIFIED", 1, "FULL")
        self.assertTrue(timeline.export()["verification"]["valid"])

    def test_tamper_detection(self):
        ledger = EvidenceLedger()
        record = ledger.append("sensor", "sensor.status", "nominal")
        record["value"] = "compromised"
        self.assertFalse(verify_evidence_chain(ledger.records)["valid"])
        timeline = EventTimeline()
        event = timeline.append(0, "start", "alpha", "VERIFIED", 1, "FULL")
        event["status"] = "BLOCKED"
        self.assertFalse(timeline.export()["verification"]["valid"])

    def test_replay_and_causal_parent_checks(self):
        ledger = EvidenceLedger()
        other = EvidenceLedger()
        record = other.append("remote", "observation", "late")
        self.assertTrue(ledger.ingest(record)["accepted"])
        replay = ledger.ingest(record)
        self.assertFalse(replay["accepted"])
        self.assertEqual(replay["reason"], "replay_detected")
        missing = copy.deepcopy(record)
        missing["record_id"] = "f" * 24
        missing["causal_parent"] = "0" * 64
        self.assertFalse(ledger.ingest(missing)["accepted"])

    def test_assessment_conflict_staleness_hypothesis_and_quarantine(self):
        ledger = EvidenceLedger()
        first = ledger.append("a", "sensor.status", "nominal", ttl=5, metadata={"uncertainty": 0.1})
        ledger.append("b", "sensor.status", "degraded", ttl=5)
        self.assertEqual(ledger.assessment("sensor.status")["status"], "BLOCKED")
        ledger.append("assurance", "evidence.quarantine", {"action": "quarantine", "record_id": first["record_id"]})
        self.assertEqual(ledger.assessment("sensor.status")["status"], "VERIFIED")
        ledger.advance(10)
        self.assertEqual(ledger.assessment("sensor.status")["status"], "UNKNOWN")
        hypothesis = EvidenceLedger()
        hypothesis.append("a", "sensor.status", "maybe", status="HYPOTHESIS")
        self.assertEqual(hypothesis.assessment("sensor.status")["status"], "HYPOTHESIS")


if __name__ == "__main__":
    unittest.main()
