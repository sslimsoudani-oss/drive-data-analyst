import unittest

from apex_frontier.contracts import validate_contract
from apex_frontier.simulator import CAMPAIGNS, run_campaign, run_campaign_suite


class CampaignTests(unittest.TestCase):
    def test_all_campaigns_meet_expected_outcomes(self):
        result = run_campaign_suite()
        self.assertEqual(len(result["campaigns"]), 17)
        self.assertTrue(result["all_expected"])
        for report in result["campaigns"]:
            with self.subTest(scenario=report["scenario"]):
                self.assertTrue(report["checks"]["expected_status_met"])
                self.assertTrue(report["checks"]["scenario_check"])
                self.assertTrue(report["checks"]["timeline_valid"])
                self.assertTrue(report["checks"]["evidence_chain_valid"])
                validate_contract("campaign-report.v1", report)

    def test_campaign_catalog_is_stable(self):
        self.assertEqual(set(CAMPAIGNS), {
            "normal_execution", "conflicting_agents", "compromised_agent", "false_sensor_evidence",
            "sensor_bias_correlation", "network_partition", "clock_skew", "delayed_replayed_messages",
            "resource_exhaustion", "concurrent_failures", "checkpoint_corruption", "recovery_partial_observability",
            "oracle_disagreement", "key_rotation_revocation", "human_intervention", "repeated_recovery_attempts",
            "objective_preservation",
        })

    def test_reproducibility_hash_is_deterministic(self):
        first = run_campaign("normal_execution", seed=77)
        second = run_campaign("normal_execution", seed=77)
        self.assertEqual(first["reproducibility_hash"], second["reproducibility_hash"])
        self.assertEqual(first["status"], second["status"])

    def test_unknown_campaign_is_rejected(self):
        with self.assertRaises(ValueError):
            run_campaign("not-a-campaign")


if __name__ == "__main__":
    unittest.main()
