import unittest

from apex_frontier.invariants import INVARIANT_IDS, apply_event, bounded_model_check, initial_model, invariant_violations


class InvariantTests(unittest.TestCase):
    def test_ten_machine_checkable_invariants_are_declared(self):
        self.assertEqual(len(INVARIANT_IDS), 10)
        self.assertIn("adaptive_trust_within_dimension_ceiling", INVARIANT_IDS)
        self.assertIn("mission_objectives_preserved", INVARIANT_IDS)

    def test_rejected_event_fails_closed_and_remains_visible(self):
        state, accepted, violations = apply_event(initial_model(), {"type": "erase_failure"})
        self.assertFalse(accepted)
        self.assertEqual(state["authority_level"], "RESTRICTED")
        self.assertTrue(state["failure_visible"])
        self.assertIn("erase_failure", state["failure_history"])

    def test_trust_ceiling_cannot_exceed_dimension(self):
        state = initial_model()
        state["trust_ceiling"] = 0.9
        state["trust_dimensions"]["evidence"] = 0.2
        self.assertIn("adaptive_trust_within_dimension_ceiling", invariant_violations(state))

    def test_bounded_model_check_has_no_observed_violations(self):
        result = bounded_model_check(3)
        self.assertEqual(result["violations"], [])
        self.assertEqual(result["sequences_checked"], 3615)
        self.assertEqual(result["states_checked"], 10590)
        self.assertEqual(result["assurance_level"], "bounded model checking; not a formal proof")

    def test_depth_bounds_are_enforced(self):
        for depth in (0, 6):
            with self.subTest(depth=depth), self.assertRaises(ValueError):
                bounded_model_check(depth)


if __name__ == "__main__":
    unittest.main()
