import unittest

from apex_aerospace.contracts import validate_scenario_report
from apex_aerospace.scenarios import SCENARIO_FUNCTIONS, run_all_scenarios


class ScenarioTests(unittest.TestCase):
    def test_all_ten_scenarios_have_expected_results(self):
        result = run_all_scenarios()
        self.assertEqual(len(result["scenarios"]), 10)
        self.assertEqual(len(SCENARIO_FUNCTIONS), 10)
        self.assertTrue(result["all_expected"])

    def test_all_assurance_states_are_observed(self):
        result = run_all_scenarios()
        self.assertEqual(
            set(result["status_coverage"]),
            {"VERIFIED", "HYPOTHESIS", "UNKNOWN", "BLOCKED", "RECOVERY_PENDING", "RECOVERY_VERIFIED"},
        )

    def test_every_scenario_has_execution_evidence(self):
        result = run_all_scenarios()
        for scenario in result["scenarios"]:
            self.assertTrue(scenario["evidence"]["records"])
            self.assertTrue(scenario["decisions"]["nodes"])
            self.assertTrue(scenario["simulated"])
            validate_scenario_report(scenario)

    def test_invalid_evidence_scenario_reports_tamper(self):
        result = run_all_scenarios()
        scenario = next(item for item in result["scenarios"] if item["scenario"] == "invalid_or_stale_evidence")
        self.assertFalse(scenario["evidence"]["verification"]["valid"])
        self.assertTrue(scenario["checks"]["tamper_detected"])


if __name__ == "__main__":
    unittest.main()
