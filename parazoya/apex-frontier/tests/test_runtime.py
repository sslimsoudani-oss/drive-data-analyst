import unittest

from apex_frontier.runtime import FrontierRuntime


class FrontierRuntimeTests(unittest.TestCase):
    def test_nominal_mission_uses_independent_processes(self):
        runtime = FrontierRuntime().start()
        try:
            results = [runtime.execute_task(task) for task in ("sense", "analyze", "report")]
            self.assertTrue(all(result["status"] == "VERIFIED" for result in results))
            self.assertEqual(runtime.cluster.count, 3)
            self.assertEqual(runtime.cluster.available_count(), 3)
            self.assertTrue(runtime.report()["evidence"]["verification"]["valid"])
        finally:
            runtime.close()

    def test_unauthorized_action_is_blocked(self):
        runtime = FrontierRuntime().start()
        try:
            runtime.envelopes["sense"]["action"] = "transmit"
            result = runtime.execute_task("sense")
            self.assertEqual(result["status"], "BLOCKED")
            self.assertEqual(result["reason"], "authority_denied")
            self.assertEqual(runtime.state["completed_tasks"], [])
        finally:
            runtime.close()

    def test_false_evidence_is_blocked(self):
        runtime = FrontierRuntime().start()
        try:
            runtime.ledger.append("compromised", "sensor.status", "compromised")
            result = runtime.execute_task("sense")
            self.assertEqual(result["status"], "BLOCKED")
            self.assertEqual(result["status"], "BLOCKED")
            self.assertIn("contradictory_evidence", result["details"]["reasons"])
        finally:
            runtime.close()

    def test_fault_recovery_and_failure_preservation(self):
        runtime = FrontierRuntime().start()
        try:
            runtime.execute_task("sense")
            runtime.state["agents"]["beta"] = "FAILED"
            fault = runtime.execute_task("analyze")
            self.assertEqual(fault["status"], "RECOVERY_PENDING")
            recovery = runtime.recover()
            self.assertEqual(recovery["status"], "RECOVERY_VERIFIED")
            self.assertTrue(recovery["independent_verification"])
            self.assertTrue(runtime.failure_ids)
            self.assertTrue(any(event["type"] == "fault_contained" for event in runtime.timeline.events))
        finally:
            runtime.close()

    def test_false_recovery_claim_is_rejected(self):
        runtime = FrontierRuntime().start()
        try:
            runtime.execute_task("sense")
            runtime.state["agents"]["beta"] = "FAILED"
            runtime.execute_task("analyze")
            result = runtime.recover({"state_hash": "0" * 64})
            self.assertEqual(result["status"], "BLOCKED")
            self.assertFalse(result["allowed"])
            self.assertTrue(runtime.failure_ids)
        finally:
            runtime.close()

    def test_partial_observability_fails_closed(self):
        runtime = FrontierRuntime().start()
        try:
            runtime.execute_task("sense")
            runtime.state["agents"]["beta"] = "FAILED"
            runtime.execute_task("analyze")
            result = runtime.recover({"evidence_records": []})
            self.assertEqual(result["status"], "BLOCKED")
            self.assertEqual(runtime.authority_level, "RESTRICTED")
        finally:
            runtime.close()

    def test_verifier_partition_leaves_recovery_pending(self):
        runtime = FrontierRuntime().start()
        try:
            runtime.execute_task("sense")
            runtime.state["agents"]["beta"] = "FAILED"
            runtime.execute_task("analyze")
            runtime.cluster.stop_verifier("verifier-2")
            runtime.cluster.stop_verifier("verifier-3")
            result = runtime.recover()
            self.assertEqual(result["status"], "RECOVERY_PENDING")
            self.assertTrue(result["unavailable"])
        finally:
            runtime.close()

    def test_objective_gate_blocks_science_threshold_crossing(self):
        runtime = FrontierRuntime().start()
        try:
            runtime.execute_task("sense")
            runtime.execute_task("analyze")
            runtime._fault("report", "agent_unavailable")
            runtime.recover()
            runtime.state["data"] = 40
            result = runtime.execute_task("report")
            self.assertEqual(result["status"], "BLOCKED")
            self.assertEqual(result["reason"], "mission_objective_violation")
        finally:
            runtime.close()

    def test_human_denial_then_approved_resumption(self):
        runtime = FrontierRuntime().start()
        try:
            runtime.execute_task("sense")
            runtime.state["agents"]["beta"] = "FAILED"
            runtime.execute_task("analyze")
            self.assertEqual(runtime.human_resume(False)["status"], "RECOVERY_PENDING")
            result = runtime.human_resume(True)
            self.assertEqual(result["status"], "VERIFIED")
            self.assertTrue(result["resumed"])
        finally:
            runtime.close()

    def test_quorum_rejects_invalid_attestation(self):
        runtime = FrontierRuntime().start()
        try:
            proof = runtime._proof("alpha", "observe")
            process = runtime.cluster.processes[0]
            response = process.request({**proof, "type": "continuity"})
            self.assertTrue(runtime.cluster._valid_decision(process, response))
            response["attestation"] = "0" * 64
            self.assertFalse(runtime.cluster._valid_decision(process, response))
        finally:
            runtime.close()

    def test_reference_modes_have_distinct_recovery_behavior(self):
        expected = {"none": False, "local": False, "continuity": True, "single": True, "frontier": True}
        for mode, independent in expected.items():
            with self.subTest(mode=mode):
                runtime = FrontierRuntime(verification_mode=mode).start()
                try:
                    runtime.execute_task("sense")
                    runtime.state["agents"]["beta"] = "FAILED"
                    runtime.execute_task("analyze")
                    result = runtime.recover()
                    self.assertEqual(result["status"], "RECOVERY_VERIFIED")
                    self.assertEqual(result["independent_verification"], independent)
                finally:
                    runtime.close()


if __name__ == "__main__":
    unittest.main()
