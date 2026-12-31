import platform
import statistics
import time

from .memory import MemoryStore
from .recovery import RecoveryManager
from .tools import ToolRegistry, calculate, hash_text


def _percentile(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = min(len(ordered) - 1, int(len(ordered) * percentile))
    return ordered[index]


def run_benchmark(iterations: int = 100) -> dict:
    if iterations < 1:
        raise ValueError("iterations must be positive")
    memory = MemoryStore()
    registry = ToolRegistry(memory)
    recovery = RecoveryManager()
    checkpoint = recovery.create(memory, "benchmark")
    operations = {
        "calculate": lambda: calculate("2 + 3 * 4"),
        "hash": lambda: hash_text("apex"),
        "echo": lambda: registry.invoke("echo", {"text": "apex"}),
        "memory_write_read": lambda: (memory.set("benchmark", "value"), memory.get("benchmark")),
        "verified_restore": lambda: recovery.restore(checkpoint.checkpoint_id, memory, checkpoint.memory_hash),
    }
    measurements = {}
    for name, operation in operations.items():
        samples = []
        started = time.perf_counter()
        for _ in range(iterations):
            sample_started = time.perf_counter()
            operation()
            samples.append((time.perf_counter() - sample_started) * 1000)
        total = time.perf_counter() - started
        measurements[name] = {
            "iterations": iterations,
            "total_seconds": total,
            "mean_ms": statistics.fmean(samples),
            "p95_ms": _percentile(samples, 0.95),
        }
    return {
        "iterations": iterations,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "operations": measurements,
    }
