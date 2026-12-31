import unittest

from apex.contracts import GenesisAdapter, validate_event
from apex.evidence import EvidenceLog


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.log = EvidenceLog(clock=lambda: "2026-01-01T00:00:00Z")

    def test_hash_chain_verifies(self):
        self.log.append("run.started", "run-0001", {"goal": "echo hello"})
        self.log.append("run.finished", "run-0001", {"status": "completed"})
        self.assertTrue(self.log.verify())
        self.assertEqual(self.log.verification_report()["event_count"], 2)

    def test_events_match_contract(self):
        event = self.log.append("run.started", "run-0001", {"goal": "echo hello"})
        validate_event(event)

    def test_tampered_event_detected(self):
        event = self.log.append("run.started", "run-0001", {"goal": "echo hello"})
        event["data"]["goal"] = "echo tampered"
        self.assertFalse(self.log.verify())

    def test_broken_link_detected(self):
        self.log.append("run.started", "run-0001", {})
        self.log.append("run.finished", "run-0001", {})
        self.log.events[1]["previous_hash"] = "0" * 64
        self.assertFalse(self.log.verify())

    def test_adapter_round_trip(self):
        event = self.log.append("run.started", "run-0001", {"goal": "echo hello"})
        adapter = GenesisAdapter()
        envelope = adapter.to_envelope(event)
        self.assertEqual(adapter.from_envelope(envelope), event)

    def test_adapter_rejects_wrong_version(self):
        event = self.log.append("run.started", "run-0001", {})
        envelope = GenesisAdapter().to_envelope(event)
        envelope["data"]["adapter"] = "genesis.adapter.v0"
        with self.assertRaises(ValueError):
            GenesisAdapter().from_envelope(envelope)


if __name__ == "__main__":
    unittest.main()
