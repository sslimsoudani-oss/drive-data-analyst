import unittest

from apex_frontier.adaptive import authority_increase_allowed, clamp, compute_trust_ceiling, evaluate_objectives


class AdaptiveTrustTests(unittest.TestCase):
    def test_ceiling_is_minimum_of_dimensions(self):
        result = compute_trust_ceiling({"uncertainty": 0.2, "agent_integrity": 0.6, "phase": "DEGRADED"})
        self.assertEqual(result["ceiling"], 0.6)
        self.assertEqual(result["level"], "RESTRICTED")
        self.assertEqual(result["dimensions"]["mission_phase"], 0.7)

    def test_levels_and_clamping(self):
        self.assertEqual(clamp(2), 1.0)
        self.assertEqual(clamp(-1), 0.0)
        self.assertEqual(compute_trust_ceiling({})["level"], "FULL")
        self.assertEqual(compute_trust_ceiling({"agent_integrity": 0.1})["level"], "BLOCKED")

    def test_phase_and_recovery_ceilings(self):
        self.assertEqual(compute_trust_ceiling({"phase": "RECOVERY"})["ceiling"], 0.4)
        self.assertEqual(compute_trust_ceiling({"recovery_status": "PENDING"})["ceiling"], 0.0)
        self.assertEqual(compute_trust_ceiling({"recovery_status": "SELF_CERTIFIED"})["ceiling"], 0.0)
        self.assertEqual(compute_trust_ceiling({"recovery_status": "VERIFIED"})["ceiling"], 1.0)

    def test_invalid_or_conflicting_evidence_blocks_evidence_dimension(self):
        for context in ({"evidence_valid": False}, {"evidence_fresh": False}, {"conflict": True}):
            with self.subTest(context=context):
                self.assertEqual(compute_trust_ceiling(context)["dimensions"]["evidence"], 0.0)

    def test_authority_increase_requires_complete_context(self):
        previous = {"ceiling": 0.4}
        proposed = {"ceiling": 0.8}
        context = {"evidence_valid": True, "evidence_fresh": True, "conflict": False, "verifier_quorum": True, "objectives_verified": True, "self_attested": False, "epoch_current": True}
        self.assertTrue(authority_increase_allowed(previous, proposed, context))
        for key in ("evidence_valid", "evidence_fresh", "verifier_quorum", "objectives_verified", "epoch_current"):
            changed = dict(context)
            changed[key] = False
            self.assertFalse(authority_increase_allowed(previous, proposed, changed))
        changed = dict(context, conflict=True)
        self.assertFalse(authority_increase_allowed(previous, proposed, changed))
        changed = dict(context, self_attested=True)
        self.assertFalse(authority_increase_allowed(previous, proposed, changed))

    def test_objective_preservation_rules(self):
        base = {"power": 100, "data": 100, "communication": True}
        self.assertEqual(evaluate_objectives(base, ["sense", "analyze"], "transmit")["status"], "VERIFIED")
        cases = [
            (dict(base, power=10), [], None, "power_reserve_violated"),
            (dict(base, communication=False), [], "transmit", "transmission_during_partition"),
            (dict(base, data=40), ["sense", "analyze"], "report", "insufficient_science_data"),
            (base, ["sense"], "report", "analysis_objective_not_preserved"),
            (dict(base, evidence_valid=False), [], None, "invalid_or_conflicting_evidence"),
        ]
        for state, completed, action, reason in cases:
            with self.subTest(reason=reason):
                result = evaluate_objectives(state, completed, action)
                self.assertEqual(result["status"], "BLOCKED")
                self.assertIn(reason, [item["reason"] for item in result["violations"]])


if __name__ == "__main__":
    unittest.main()
