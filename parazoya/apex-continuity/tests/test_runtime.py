import unittest

from apex_continuity.runtime import ContinuityRuntime


class RuntimeTests(unittest.TestCase):
    def test_nominal_quorum_mission(self):
        runtime = ContinuityRuntime(verification_mode="quorum").start()
        try:
            results = [runtime.execute_task(task_id) for task_id in ("sense", "analyze", "report")]
            self.assertTrue(all(result["status"] == "VERIFIED" for result in results))
            self.assertEqual(runtime.state["completed_tasks"], ["sense", "analyze", "report"])
        finally:
            runtime.close()

    def test_false_recovery_is_rejected_and_failure_remains(self):
        runtime = ContinuityRuntime(verification_mode="quorum").start()
        try:
            runtime.execute_task("sense")
            runtime._fault("analyze", "agent_unavailable")
            failure_id = runtime.last_failure_id
            result = runtime.recover({"state_hash": "0" * 64})
            self.assertEqual(result["status"], "BLOCKED")
            self.assertIn(failure_id, runtime.failure_ids)
            self.assertTrue(any(record["record_id"] == failure_id for record in runtime.ledger.records))
        finally:
            runtime.close()

    def test_post_recovery_actions_still_require_quorum(self):
        runtime = ContinuityRuntime(verification_mode="quorum").start()
        try:
            runtime.execute_task("sense")
            runtime._fault("analyze", "agent_unavailable")
            self.assertEqual(runtime.recover()["status"], "RECOVERY_VERIFIED")
            runtime.cluster.stop_verifier("verifier-2")
            runtime.cluster.stop_verifier("verifier-3")
            result = runtime.execute_task("analyze")
            self.assertEqual(result["status"], "BLOCKED")
            self.assertEqual(result["reason"], "continuity_denied")
        finally:
            runtime.close()

    def test_epoch_rotation_and_human_resume(self):
        runtime = ContinuityRuntime(verification_mode="quorum").start()
        try:
            old = runtime.envelopes["sense"]
            rotation = runtime.rotate_epoch()
            self.assertEqual(rotation["new_epoch"], 2)
            self.assertFalse(runtime.authority.verify(old, runtime.mission_id, "alpha", "observe", 0, 5, 2)["allowed"])
            runtime.execute_task("sense")
            runtime.state["agents"]["beta"] = "FAILED"
            runtime.execute_task("analyze")
            self.assertEqual(runtime.human_resume(False)["status"], "RECOVERY_PENDING")
            self.assertEqual(runtime.human_resume(True)["status"], "VERIFIED")
        finally:
            runtime.close()

    def test_quarantine_and_replan(self):
        runtime = ContinuityRuntime(verification_mode="local").start()
        try:
            initial = runtime.ledger.latest("sensor.status")
            runtime.ledger.append("nova", "sensor.status", "degraded")
            self.assertEqual(runtime.ledger.assessment("sensor.status")["status"], "BLOCKED")
            runtime.quarantine_record(initial["record_id"])
            self.assertEqual(runtime.ledger.assessment("sensor.status")["status"], "VERIFIED")
            runtime.execute_task("sense")
            self.assertEqual([task["task_id"] for task in runtime.replan()], ["analyze"])
        finally:
            runtime.close()


if __name__ == "__main__":
    unittest.main()
