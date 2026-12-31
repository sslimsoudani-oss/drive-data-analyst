import unittest

from apex.engine import ApexEngine
from apex.memory import MemoryStore
from apex.recovery import RecoveryError, RecoveryManager
from apex.tools import ToolError, ToolSpec


class FaultInjectionTests(unittest.TestCase):
    def test_approver_exception_fails_closed(self):
        def broken_approver(call):
            raise RuntimeError("approver unavailable")

        result = ApexEngine(allow_writes=True, approver=broken_approver).run("remember answer=42")
        self.assertEqual(result["status"], "approval_required")
        self.assertEqual(result["memory"], {})

    def test_tool_exception_is_contained(self):
        engine = ApexEngine()
        engine.registry._specs["calculate"] = ToolSpec(
            "calculate",
            "injected failure",
            True,
            lambda args: (_ for _ in ()).throw(ToolError("injected_failure", "injected")),
        )
        result = engine.run("calculate 1+1")
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["failure_reason"], "injected_failure")

    def test_corrupted_checkpoint_blocks_restore(self):
        memory = MemoryStore()
        recovery = RecoveryManager()
        checkpoint = recovery.create(memory)
        checkpoint.memory_hash = "0" * 64
        with self.assertRaises(RecoveryError):
            recovery.restore(checkpoint.checkpoint_id, memory)

    def test_missing_checkpoint_blocks_restore(self):
        with self.assertRaises(RecoveryError):
            RecoveryManager().restore("missing", MemoryStore())


if __name__ == "__main__":
    unittest.main()
