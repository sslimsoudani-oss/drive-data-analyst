import unittest

from apex_continuity.runtime import ContinuityRuntime


class ClusterTests(unittest.TestCase):
    def test_separate_processes_and_quorum(self):
        runtime = ContinuityRuntime(verification_mode="quorum").start()
        try:
            result = runtime.cluster.request_continuity(runtime._proof())
            self.assertTrue(result["allowed"])
            self.assertEqual(len({process.process.pid for process in runtime.cluster.processes}), 3)
            self.assertEqual(len({response["verifier_id"] for response in result["responses"]}), 3)
        finally:
            runtime.close()

    def test_oracle_disagreement_has_no_quorum(self):
        runtime = ContinuityRuntime(verification_mode="quorum").start()
        try:
            runtime.cluster.fault_inject("verifier-1", "oracle_disagreement")
            runtime.cluster.stop_verifier("verifier-3")
            result = runtime.cluster.request_continuity(runtime._proof())
            self.assertFalse(result["allowed"])
            self.assertEqual(result["quorum"], 0)
        finally:
            runtime.close()

    def test_verifier_unavailability_fails_closed(self):
        runtime = ContinuityRuntime(verification_mode="quorum").start()
        try:
            runtime.cluster.stop_verifier("verifier-2")
            runtime.cluster.stop_verifier("verifier-3")
            result = runtime.cluster.request_continuity(runtime._proof())
            self.assertFalse(result["allowed"])
            self.assertTrue(result["unavailable"])
        finally:
            runtime.close()

    def test_common_mode_state_corruption_is_detected(self):
        runtime = ContinuityRuntime(verification_mode="quorum").start()
        try:
            runtime.cluster.fault_inject("verifier-1", "state_corruption")
            runtime.cluster.fault_inject("verifier-2", "state_corruption")
            result = runtime.cluster.request_continuity(runtime._proof())
            self.assertFalse(result["allowed"])
        finally:
            runtime.close()


if __name__ == "__main__":
    unittest.main()
