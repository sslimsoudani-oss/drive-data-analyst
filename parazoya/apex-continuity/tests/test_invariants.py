import unittest

from apex_continuity.invariants import INVARIANT_IDS, apply_event, bounded_model_check, initial_model, invariant_violations


class InvariantTests(unittest.TestCase):
    def test_each_invariant_is_machine_checkable(self):
        cases = [
            ("action_within_authority", {"action_envelope_ok": False}),
            ("invalid_evidence_cannot_increase_authority", {"evidence_valid": False}),
            ("recovery_cannot_certify_itself", {"recovery_self_attested": True, "authority_level": "CONTINUITY_VERIFIED"}),
            ("obsolete_epoch_cannot_be_restored", {"authority_level": "CONTINUITY_VERIFIED", "recovery_epoch": 1, "current_epoch": 2}),
            ("verification_loss_restricts_authority", {"verifier_quorum": False, "authority_level": "CONTINUITY_VERIFIED"}),
            ("conflict_cannot_silently_grant_permission", {"conflict": True, "authority_level": "CONTINUITY_VERIFIED"}),
            ("failed_verification_remains_visible", {"failure_history": ["failure"], "failure_visible": False}),
            ("recovery_cannot_erase_original_failure", {"failure_history": ["failure"], "failure_erased": True}),
        ]
        self.assertEqual(len(INVARIANT_IDS), 8)
        for expected, changes in cases:
            state = initial_model()
            state.update(changes)
            self.assertIn(expected, invariant_violations(state))

    def test_bounded_model_check_has_no_violations(self):
        result = bounded_model_check(3)
        self.assertTrue(result["bounded"])
        self.assertEqual(result["violations"], [])
        self.assertIn("not a formal proof", result["assurance_level"])
        self.assertGreater(result["sequences_checked"], 0)

    def test_self_certified_recovery_cannot_be_overridden(self):
        state = initial_model()
        state, accepted, _ = apply_event(state, {"type": "recovery_self"})
        self.assertFalse(accepted)
        state, accepted, violations = apply_event(state, {"type": "quorum_allow"})
        self.assertFalse(accepted)
        self.assertEqual(state["authority_level"], "RESTRICTED")
        self.assertEqual(violations, [])


if __name__ == "__main__":
    unittest.main()
