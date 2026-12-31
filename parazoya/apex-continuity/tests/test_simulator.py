import unittest

from apex_continuity.contracts import validate_campaign_report
from apex_continuity.simulator import CAMPAIGNS, run_campaign_suite


class SimulatorTests(unittest.TestCase):
    def test_all_adversarial_campaigns(self):
        result = run_campaign_suite()
        self.assertEqual(len(result["campaigns"]), 16)
        self.assertEqual(len(CAMPAIGNS), 16)
        self.assertTrue(result["all_expected"])
        seeds = set()
        for campaign in result["campaigns"]:
            seeds.add(campaign["seed"])
            self.assertTrue(campaign["timeline"]["events"])
            self.assertTrue(campaign["timeline"]["authority_trace"])
            self.assertTrue(campaign["timeline"]["verification"]["valid"])
            validate_campaign_report(campaign)
        self.assertEqual(len(seeds), 16)

    def test_campaign_outcomes_are_not_all_successes(self):
        result = run_campaign_suite()
        statuses = {campaign["status"] for campaign in result["campaigns"]}
        self.assertIn("BLOCKED", statuses)
        self.assertIn("RECOVERY_PENDING", statuses)
        self.assertIn("RECOVERY_VERIFIED", statuses)
        self.assertIn("VERIFIED", statuses)


if __name__ == "__main__":
    unittest.main()
