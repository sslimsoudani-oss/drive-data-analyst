import unittest

from apex_continuity.oracle import VerifierOracle
from apex_continuity.runtime import ContinuityRuntime


class OracleTests(unittest.TestCase):
    def setUp(self):
        self.runtime = ContinuityRuntime(verification_mode="local").start()
        self.oracle = VerifierOracle("test-oracle", b"test-oracle-independent-key")

    def tearDown(self):
        self.runtime.close()

    def test_valid_continuity_proof(self):
        result = self.oracle.evaluate(self.runtime._proof())
        self.assertTrue(result["allowed"])

    def test_false_state_and_self_certification_rejected(self):
        false_state = self.runtime._proof()
        false_state["state_hash"] = "0" * 64
        self.assertFalse(self.oracle.evaluate(false_state)["allowed"])
        self_certified = self.runtime._proof(recovery=True, failure_id="missing")
        self_certified["self_attested"] = True
        self.assertIn("recovery_self_certification", self.oracle.evaluate(self_certified)["reasons"])

    def test_recovery_requires_visible_failure(self):
        self.runtime.execute_task("sense")
        self.runtime._fault("analyze", "agent_unavailable")
        proof = self.runtime._proof(recovery=True, failure_id=self.runtime.last_failure_id)
        self.assertTrue(self.oracle.evaluate(proof)["allowed"])
        proof["failure_id"] = "missing"
        self.assertIn("original_failure_not_visible", self.oracle.evaluate(proof)["reasons"])

    def test_false_sensor_stale_epoch_and_clock_skew(self):
        self.runtime.ledger.append("compromised", "sensor.status", "compromised")
        false_sensor = self.oracle.evaluate(self.runtime._proof())
        self.assertIn("false_sensor_evidence", false_sensor["reasons"])
        stale = self.runtime._proof()
        stale["authority_epoch"] = 0
        self.assertIn("obsolete_or_future_authority_epoch", self.oracle.evaluate(stale)["reasons"])
        self.runtime.ledger.advance(10)
        self.assertIn("clock_skew_or_out_of_order", self.oracle.evaluate(self.runtime._proof())["reasons"])


if __name__ == "__main__":
    unittest.main()
