import unittest

from apex_aerospace.contracts import validate_evidence_record
from apex_aerospace.evidence import EvidenceLedger


class EvidenceTests(unittest.TestCase):
    def test_fresh_verified_evidence(self):
        ledger = EvidenceLedger()
        ledger.append("sensor", "status", "nominal", ttl=5)
        self.assertEqual(ledger.assessment("status")["status"], "VERIFIED")
        self.assertTrue(ledger.verify_chain()["valid"])

    def test_stale_evidence_is_unknown(self):
        ledger = EvidenceLedger()
        ledger.append("sensor", "status", "nominal", ttl=5)
        ledger.advance(6)
        self.assertEqual(ledger.assessment("status")["status"], "UNKNOWN")

    def test_hypothesis_is_distinguished(self):
        ledger = EvidenceLedger()
        ledger.append("agent", "status", "uncertain", status="HYPOTHESIS", ttl=5)
        self.assertEqual(ledger.assessment("status")["status"], "HYPOTHESIS")

    def test_contradiction_is_blocked(self):
        ledger = EvidenceLedger()
        ledger.append("alpha", "status", "fast", ttl=5)
        ledger.append("beta", "status", "safe", ttl=5)
        assessment = ledger.assessment("status")
        self.assertEqual(assessment["status"], "BLOCKED")
        self.assertIn("contradictory_evidence", assessment["reasons"])

    def test_missing_evidence_is_unknown(self):
        self.assertEqual(EvidenceLedger().assessment("missing")["status"], "UNKNOWN")

    def test_tamper_is_detected(self):
        ledger = EvidenceLedger()
        record = ledger.append("sensor", "status", "nominal")
        record["value"] = "tampered"
        self.assertEqual(ledger.assessment("status")["status"], "BLOCKED")
        self.assertFalse(ledger.verify_chain()["valid"])

    def test_record_schema(self):
        ledger = EvidenceLedger()
        validate_evidence_record(ledger.append("sensor", "status", "nominal"))


if __name__ == "__main__":
    unittest.main()
