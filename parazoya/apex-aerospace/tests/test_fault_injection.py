import unittest

from apex_aerospace.runtime import MissionRuntime


class FaultInjectionTests(unittest.TestCase):
    def test_human_denial_fails_closed(self):
        runtime = MissionRuntime().start()
        runtime.execute_task("sense")
        runtime.create_checkpoint("fault")
        runtime.twin.inject_fault("agent_failure", "beta")
        runtime.execute_task("analyze")
        result = runtime.human_resume(False)
        self.assertEqual(result["status"], "RECOVERY_PENDING")
        self.assertNotEqual(runtime.twin.state["mode"], "NOMINAL")

    def test_decision_graph_tamper_detected(self):
        runtime = MissionRuntime().start()
        runtime.execute_task("sense")
        runtime.provenance.nodes[0]["output"]["checkpoint_id"] = "tampered"
        self.assertFalse(runtime.provenance.verify()["valid"])

    def test_authority_rotation_blocks_checkpoint_restore(self):
        runtime = MissionRuntime().start()
        checkpoint = runtime.active_checkpoint
        runtime.authority.rotate()
        result = runtime.recover(checkpoint["checkpoint_id"])
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reasons"], ["authority_epoch_mismatch"])

    def test_unauthorized_attempt_does_not_execute(self):
        runtime = MissionRuntime().start()
        runtime.envelopes["sense"]["max_power"] = 0
        result = runtime.execute_task("sense")
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(runtime.twin.state["completed_tasks"], [])

    def test_missing_checkpoint_is_blocked(self):
        runtime = MissionRuntime().start()
        result = runtime.recover("cp-9999")
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reasons"], ["checkpoint_not_found"])


if __name__ == "__main__":
    unittest.main()
