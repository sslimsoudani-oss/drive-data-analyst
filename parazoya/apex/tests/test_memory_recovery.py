import tempfile
import unittest
from pathlib import Path

from apex.memory import MemoryError, MemoryStore
from apex.recovery import RecoveryError, RecoveryManager


class MemoryRecoveryTests(unittest.TestCase):
    def test_set_get_and_keys(self):
        memory = MemoryStore()
        memory.set("answer", "42")
        self.assertEqual(memory.get("answer"), "42")
        self.assertEqual(memory.keys(), ["answer"])

    def test_invalid_key_rejected(self):
        memory = MemoryStore()
        with self.assertRaises(MemoryError):
            memory.set("../secret", "value")

    def test_persistent_store_reloads(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "memory.json"
            memory = MemoryStore(path)
            memory.set("answer", "42")
            reloaded = MemoryStore(path)
            self.assertEqual(reloaded.get("answer"), "42")

    def test_snapshot_restore(self):
        memory = MemoryStore()
        memory.set("before", "yes")
        snapshot = memory.snapshot()
        memory.set("after", "yes")
        memory.restore(snapshot)
        self.assertEqual(memory.keys(), ["before"])

    def test_checkpoint_restore_verifies_hash(self):
        memory = MemoryStore()
        memory.set("before", "yes")
        recovery = RecoveryManager(clock=lambda: "2026-01-01T00:00:00Z")
        checkpoint = recovery.create(memory, "test")
        memory.set("after", "yes")
        result = recovery.restore(checkpoint.checkpoint_id, memory, checkpoint.memory_hash)
        self.assertTrue(result["verified"])
        self.assertEqual(memory.keys(), ["before"])

    def test_tampered_checkpoint_rejected(self):
        memory = MemoryStore()
        recovery = RecoveryManager()
        checkpoint = recovery.create(memory, "test")
        checkpoint.data["injected"] = "tamper"
        with self.assertRaises(RecoveryError):
            recovery.restore(checkpoint.checkpoint_id, memory)

    def test_expected_hash_mismatch_rejected(self):
        memory = MemoryStore()
        recovery = RecoveryManager()
        checkpoint = recovery.create(memory, "test")
        with self.assertRaises(RecoveryError):
            recovery.restore(checkpoint.checkpoint_id, memory, "0" * 64)


if __name__ == "__main__":
    unittest.main()
