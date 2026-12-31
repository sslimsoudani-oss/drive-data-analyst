from dataclasses import dataclass
from typing import Callable

from .evidence import canonical_json, sha256_text, utc_now
from .memory import MemoryStore


class RecoveryError(RuntimeError):
    pass


@dataclass
class Checkpoint:
    checkpoint_id: str
    label: str
    created_at: str
    memory_hash: str
    data: dict

    def verify(self) -> bool:
        return sha256_text(canonical_json(self.data)) == self.memory_hash


class RecoveryManager:
    def __init__(self, clock: Callable[[], str] = utc_now):
        self.clock = clock
        self._checkpoints: dict[str, Checkpoint] = {}
        self._counter = 0

    def create(self, memory: MemoryStore, label: str = "checkpoint") -> Checkpoint:
        data = memory.snapshot()
        memory_hash = sha256_text(canonical_json(data))
        self._counter += 1
        checkpoint_id = sha256_text(f"{label}:{self._counter}:{memory_hash}")[:24]
        checkpoint = Checkpoint(
            checkpoint_id=checkpoint_id,
            label=label,
            created_at=self.clock(),
            memory_hash=memory_hash,
            data=data,
        )
        self._checkpoints[checkpoint_id] = checkpoint
        return checkpoint

    def restore(self, checkpoint_id: str, memory: MemoryStore, expected_hash: str | None = None) -> dict:
        checkpoint = self._checkpoints.get(checkpoint_id)
        if checkpoint is None:
            raise RecoveryError("checkpoint_not_found")
        if expected_hash is not None and checkpoint.memory_hash != expected_hash:
            raise RecoveryError("checkpoint_hash_mismatch")
        if not checkpoint.verify():
            raise RecoveryError("checkpoint_integrity_failure")
        memory.restore(checkpoint.data)
        return {
            "checkpoint_id": checkpoint.checkpoint_id,
            "memory_hash": checkpoint.memory_hash,
            "verified": True,
        }
