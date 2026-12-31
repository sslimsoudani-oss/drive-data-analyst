import unittest

from apex_aerospace.authority import AuthorityService
from apex_aerospace.contracts import validate_checkpoint
from apex_aerospace.evidence import EvidenceLedger
from apex_aerospace.recovery import RecoveryManager


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.ledger = EvidenceLedger()
        self.ledger.append("sensor", "status", "nominal")
        self.authority = AuthorityService(b"test-authority-key-1234")
        self.recovery = RecoveryManager(self.ledger, self.authority)
        self.checkpoint = self.recovery.create("mission", {"power": 100}, 0)

    def test_verified_restore(self):
        validate_checkpoint(self.checkpoint)
        result = self.recovery.restore(self.checkpoint["checkpoint_id"])
        self.assertEqual(result["status"], "RECOVERY_VERIFIED")
        self.assertEqual(result["state"], {"power": 100})

    def test_checkpoint_tamper_blocked(self):
        self.checkpoint["state"]["power"] = 0
        result = self.recovery.restore(self.checkpoint["checkpoint_id"])
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reasons"], ["checkpoint_integrity_failure"])

    def test_evidence_tamper_blocks_restore(self):
        self.ledger.records[0]["value"] = "tampered"
        result = self.recovery.restore(self.checkpoint["checkpoint_id"])
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reasons"], ["evidence_chain_invalid"])

    def test_authority_epoch_cannot_be_restored(self):
        self.authority.rotate()
        result = self.recovery.restore(self.checkpoint["checkpoint_id"])
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reasons"], ["authority_epoch_mismatch"])

    def test_recovery_graph_statuses(self):
        self.recovery.mark_pending(self.checkpoint["checkpoint_id"])
        self.recovery.restore(self.checkpoint["checkpoint_id"])
        statuses = [node["status"] for node in self.recovery.graph["nodes"]]
        self.assertIn("RECOVERY_VERIFIED", statuses)
        self.assertTrue(any(edge["status"] == "RECOVERY_PENDING" for edge in self.recovery.graph["edges"]))


if __name__ == "__main__":
    unittest.main()
