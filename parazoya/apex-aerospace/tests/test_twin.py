import unittest

from apex_aerospace.runtime import nominal_definition
from apex_aerospace.twin import FaultError, MissionTwin


class TwinTests(unittest.TestCase):
    def setUp(self):
        self.definition = nominal_definition()
        self.twin = MissionTwin(self.definition["initial_state"])
        self.task = self.definition["tasks"][0]

    def test_simulated_execution_updates_resources(self):
        result = self.twin.execute(self.task)
        self.assertEqual(result["power"], 95.0)
        self.assertEqual(self.twin.state["completed_tasks"], ["sense"])

    def test_communication_fault(self):
        self.twin.inject_fault("communication_loss")
        task = dict(self.task, requires_comm=True)
        with self.assertRaises(FaultError) as context:
            self.twin.execute(task)
        self.assertEqual(context.exception.code, "communication_lost")

    def test_agent_failure(self):
        self.twin.inject_fault("agent_failure", "alpha")
        with self.assertRaises(FaultError) as context:
            self.twin.execute(self.task)
        self.assertEqual(context.exception.code, "agent_unavailable")

    def test_resource_exhaustion(self):
        self.twin.inject_fault("resource_exhaustion")
        with self.assertRaises(FaultError) as context:
            self.twin.execute(self.task)
        self.assertEqual(context.exception.code, "resource_exhausted")

    def test_safe_hold(self):
        self.twin.safe_hold()
        self.assertEqual(self.twin.state["mode"], "SAFE_HOLD")


if __name__ == "__main__":
    unittest.main()
