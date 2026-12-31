import unittest

from apex_continuity.convergence import CONVERGENCE_STEPS, run_convergence_suite


class ConvergenceTests(unittest.TestCase):
    def test_complete_chain_and_every_failure_transition(self):
        result = run_convergence_suite()
        self.assertTrue(result["all_expected"])
        self.assertEqual(len(result["failure_variants"]), len(CONVERGENCE_STEPS))
        nominal = result["nominal"]
        self.assertEqual(nominal["status"], "VERIFIED")
        self.assertEqual(nominal["final_state"]["completed_tasks"], ["sense", "analyze", "report"])
        self.assertEqual(
            set(nominal["convergence_contracts"]),
            {"apex", "nova", "diamond", "aion_shield", "genesis"},
        )
        self.assertEqual([step["step"] for step in nominal["chain"][:7]], CONVERGENCE_STEPS)
        for variant in result["failure_variants"]:
            self.assertEqual(variant["status"], "BLOCKED")
            self.assertTrue(variant["checks"]["chain_stopped"])


if __name__ == "__main__":
    unittest.main()
