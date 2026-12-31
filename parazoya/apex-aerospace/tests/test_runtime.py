import unittest

from apex_aerospace.contracts import validate_scenario_report
from apex_aerospace.runtime import MissionRuntime
from apex_aerospace.scenarios import nominal_multi_agent_mission


class RuntimeTests(unittest.TestCase):
    def test_nominal_mission_completes_simulation(self):
        report = nominal_multi_agent_mission()
        self.assertEqual(report["status"], "VERIFIED")
        self.assertEqual(report["final_state"]["completed_tasks"], ["sense", "analyze", "report"])
        self.assertTrue(report["checks"]["simulated_completion"])
        validate_scenario_report(report)

    def test_dependency_gate_blocks_early_task(self):
        runtime = MissionRuntime().start()
        result = runtime.execute_task("analyze")
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "dependency_not_satisfied")

    def test_authority_tamper_blocks_without_mutation(self):
        runtime = MissionRuntime().start()
        runtime.envelopes["sense"]["action"] = "transmit"
        result = runtime.execute_task("sense")
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "authority_denied")
        self.assertEqual(runtime.twin.state["completed_tasks"], [])

    def test_partial_recovery_restores_checkpoint(self):
        runtime = MissionRuntime().start()
        runtime.execute_task("sense")
        checkpoint = runtime.create_checkpoint("test")
        runtime.twin.inject_fault("agent_failure", "beta")
        self.assertEqual(runtime.execute_task("analyze")["status"], "RECOVERY_PENDING")
        result = runtime.recover(checkpoint["checkpoint_id"])
        self.assertEqual(result["status"], "RECOVERY_VERIFIED")
        self.assertEqual(runtime.twin.state["completed_tasks"], ["sense"])

    def test_human_resume_requires_approval(self):
        runtime = MissionRuntime().start()
        runtime.execute_task("sense")
        runtime.create_checkpoint("test")
        runtime.twin.inject_fault("agent_failure", "beta")
        runtime.execute_task("analyze")
        denied = runtime.human_resume(False)
        self.assertEqual(denied["status"], "RECOVERY_PENDING")
        approved = runtime.human_resume(True)
        self.assertEqual(approved["status"], "VERIFIED")
        self.assertTrue(approved["resumed"])


if __name__ == "__main__":
    unittest.main()
