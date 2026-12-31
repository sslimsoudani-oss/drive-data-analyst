import unittest

from apex_continuity.comparison import run_comparative_analysis


class ComparisonTests(unittest.TestCase):
    def test_reference_model_differences_are_measured(self):
        result = run_comparative_analysis()
        rows = {row["mode"]: row for row in result["rows"]}
        self.assertTrue(rows["none"]["unauthorized_authority_accepted"])
        self.assertTrue(rows["none"]["false_evidence_accepted"])
        self.assertTrue(rows["local"]["false_recovery_accepted"])
        self.assertFalse(rows["single"]["false_recovery_accepted"])
        self.assertFalse(rows["quorum"]["false_recovery_accepted"])
        self.assertTrue(rows["quorum"]["containment"])
        self.assertEqual(rows["quorum"]["valid_recovery_status"], "RECOVERY_VERIFIED")
        self.assertTrue(rows["quorum"]["valid_recovery_independent"])
        self.assertTrue(all(row["reproducible"] for row in result["rows"]))
        self.assertTrue(all(row["evidence_chain_valid"] for row in result["rows"]))


if __name__ == "__main__":
    unittest.main()
