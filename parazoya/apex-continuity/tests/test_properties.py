import random
import unittest

from apex_continuity.invariants import EVENT_TYPES, apply_event, initial_model, invariant_violations


class PropertyTests(unittest.TestCase):
    def test_deterministic_random_event_sequences_fail_closed(self):
        for seed in range(25):
            generator = random.Random(seed)
            state = initial_model()
            for _ in range(10):
                event_type = generator.choice(EVENT_TYPES)
                state, accepted, violations = apply_event(state, {"type": event_type, "failure_id": event_type})
                self.assertEqual(violations, [])
                self.assertEqual(invariant_violations(state), [])
                if not accepted:
                    self.assertEqual(state["authority_level"], "RESTRICTED")
                    self.assertTrue(state["failure_visible"])


if __name__ == "__main__":
    unittest.main()
