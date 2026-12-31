import unittest

from apex_aerospace.planning import ConflictResolver, MissionPlanner


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.tasks = [
            {"task_id": "report", "depends_on": ["analyze"]},
            {"task_id": "sense", "depends_on": []},
            {"task_id": "analyze", "depends_on": ["sense"]},
        ]

    def test_topological_plan(self):
        planned = MissionPlanner().plan(self.tasks)
        self.assertEqual([task["task_id"] for task in planned], ["sense", "analyze", "report"])

    def test_cycle_rejected(self):
        tasks = [{"task_id": "a", "depends_on": ["b"]}, {"task_id": "b", "depends_on": ["a"]}]
        with self.assertRaises(ValueError):
            MissionPlanner().plan(tasks)

    def test_missing_dependency_rejected(self):
        with self.assertRaises(ValueError):
            MissionPlanner().plan([{"task_id": "a", "depends_on": ["missing"]}])

    def test_remaining_dependencies(self):
        remaining = MissionPlanner().remaining(self.tasks, ["sense"])
        self.assertEqual([task["task_id"] for task in remaining], ["analyze"])

    def test_consensus_and_verified_preference(self):
        resolver = ConflictResolver()
        consensus = resolver.resolve([
            {"agent": "a", "action": "observe", "risk": 0.2, "evidence_status": "VERIFIED"},
            {"agent": "b", "action": "observe", "risk": 0.1, "evidence_status": "VERIFIED"},
        ])
        preferred = resolver.resolve([
            {"agent": "a", "action": "fast", "risk": 0.1, "evidence_status": "HYPOTHESIS"},
            {"agent": "b", "action": "safe", "risk": 0.2, "evidence_status": "VERIFIED"},
        ])
        self.assertEqual(consensus["status"], "VERIFIED")
        self.assertEqual(preferred["selected"]["action"], "safe")

    def test_unresolved_contradiction_blocked(self):
        result = ConflictResolver().resolve([
            {"agent": "a", "action": "fast", "risk": 0.1, "evidence_status": "VERIFIED"},
            {"agent": "b", "action": "safe", "risk": 0.2, "evidence_status": "VERIFIED"},
        ])
        self.assertEqual(result["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
