import unittest

from apex.engine import ApexEngine
from apex.memory import MemoryStore


class EngineTests(unittest.TestCase):
    def test_read_only_goal_completes(self):
        result = ApexEngine().run("calculate 2 + 3 * 4")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["steps"][0]["result"]["result"], 14)
        self.assertTrue(result["evidence"]["valid"])

    def test_default_write_is_blocked(self):
        result = ApexEngine().run("remember answer=42")
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["memory"], {})

    def test_approval_is_required(self):
        result = ApexEngine(allow_writes=True, approver=lambda call: False).run("remember answer=42")
        self.assertEqual(result["status"], "approval_required")
        self.assertEqual(result["memory"], {})

    def test_approved_write_and_recall(self):
        result = ApexEngine(allow_writes=True, approver=lambda call: True).run("remember answer=42 && recall answer")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["memory"]["answer"], "42")
        self.assertEqual(result["steps"][1]["result"]["value"], "42")

    def test_failed_mutation_rolls_back(self):
        memory = MemoryStore()
        memory.set("keep", "yes")
        result = ApexEngine(memory=memory, allow_writes=True, approver=lambda call: True).run("remember answer=42 && calculate 1/0")
        self.assertEqual(result["status"], "rolled_back")
        self.assertEqual(result["memory"], {"keep": "yes"})
        self.assertTrue(result["recovery"]["verified"])

    def test_invalid_goal(self):
        result = ApexEngine().run("delete everything")
        self.assertEqual(result["status"], "invalid_goal")

    def test_max_steps_enforced(self):
        result = ApexEngine().run("echo one && echo two", max_steps=1)
        self.assertEqual(result["status"], "invalid_goal")
        self.assertEqual(result["failure_reason"], "max_steps_exceeded")

    def test_evidence_tamper_detected_after_run(self):
        engine = ApexEngine()
        engine.run("echo hello")
        engine.evidence.events[0]["data"]["goal"] = "tampered"
        self.assertFalse(engine.evidence.verify())


if __name__ == "__main__":
    unittest.main()
