import unittest

from apex_continuity.contracts import validate_evidence_record
from apex_continuity.ledger import EvidenceLedger


class LedgerTests(unittest.TestCase):
    def test_fresh_verified_and_schema(self):
        ledger = EvidenceLedger()
        record = ledger.append("sensor", "status", "nominal")
        validate_evidence_record(record)
        self.assertEqual(ledger.assessment("status")["status"], "VERIFIED")
        self.assertTrue(ledger.verify_chain()["valid"])

    def test_stale_and_future_are_unknown(self):
        ledger = EvidenceLedger()
        ledger.append("sensor", "status", "nominal", ttl=2)
        ledger.advance(3)
        self.assertEqual(ledger.assessment("status")["status"], "UNKNOWN")
        future = EvidenceLedger()
        future.append("sensor", "status", "nominal")
        future.records[0]["observed_tick"] = 10
        self.assertEqual(future.assessment("status")["status"], "BLOCKED")

    def test_contradiction_and_tamper(self):
        ledger = EvidenceLedger()
        ledger.append("alpha", "status", "fast")
        ledger.append("beta", "status", "safe")
        self.assertEqual(ledger.assessment("status")["status"], "BLOCKED")
        ledger.records[0]["value"] = "tampered"
        self.assertFalse(ledger.verify_chain()["valid"])

    def test_replay_and_causal_parent(self):
        ledger = EvidenceLedger()
        other = EvidenceLedger()
        record = other.append("remote", "observation", "late")
        self.assertTrue(ledger.ingest(record)["accepted"])
        replay = ledger.ingest(record)
        self.assertFalse(replay["accepted"])
        self.assertEqual(replay["reason"], "replay_detected")
        missing = dict(record)
        missing["record_id"] = "f" * 24
        missing["causal_parent"] = "0" * 64
        self.assertEqual(ledger.ingest(missing)["reason"], "invalid_record_hash")

    def test_quarantine_preserves_history_but_restricts_current_evidence(self):
        ledger = EvidenceLedger()
        initial = ledger.append("sensor", "status", "nominal")
        ledger.append("nova", "status", "degraded")
        self.assertEqual(ledger.assessment("status")["status"], "BLOCKED")
        ledger.append("assurance", "evidence.quarantine", {"action": "quarantine", "record_id": initial["record_id"]})
        self.assertEqual(ledger.assessment("status")["status"], "VERIFIED")
        self.assertTrue(ledger.verify_chain()["valid"])


if __name__ == "__main__":
    unittest.main()
