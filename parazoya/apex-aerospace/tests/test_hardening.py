import unittest

from apex_aerospace.evidence import EvidenceLedger
from apex_aerospace.planning import RiskAdaptiveExecutionController
from apex_aerospace.runtime import MissionRuntime, nominal_definition


class HardeningTests(unittest.TestCase):
    def test_uncertainty_propagates_to_assessment(self):
        ledger = EvidenceLedger()
        ledger.append("sensor", "status", "nominal", metadata={"uncertainty": 0.8})
        assessment = ledger.assessment("status")
        self.assertEqual(assessment["status"], "HYPOTHESIS")
        self.assertEqual(assessment["uncertainty"], 0.8)
        self.assertIn("uncertainty_exceeded", assessment["reasons"])

    def test_risk_controller_blocks_extreme_uncertainty(self):
        task = nominal_definition()["tasks"][0]
        state = nominal_definition()["initial_state"]
        result = RiskAdaptiveExecutionController().evaluate(task, {"uncertainty": 0.95}, state)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reasons"], ["risk_envelope_exceeded"])

    def test_replan_returns_dependency_ready_tasks(self):
        runtime = MissionRuntime().start()
        runtime.execute_task("sense")
        remaining = runtime.replan()
        self.assertEqual([task["task_id"] for task in remaining], ["analyze"])
        runtime.execute_task("analyze")
        remaining = runtime.replan()
        self.assertEqual([task["task_id"] for task in remaining], ["report"])

    def test_fault_result_contains_diagnosis(self):
        runtime = MissionRuntime().start()
        runtime.execute_task("sense")
        runtime.execute_task("analyze")
        runtime.twin.inject_fault("communication_loss")
        result = runtime.execute_task("report")
        self.assertEqual(result["status"], "RECOVERY_PENDING")
        self.assertEqual(result["diagnosis"], "downlink_or_ground_segment_unavailable")


if __name__ == "__main__":
    unittest.main()
