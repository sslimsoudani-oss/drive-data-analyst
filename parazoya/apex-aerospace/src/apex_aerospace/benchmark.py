import platform
import statistics
import time

from .authority import AuthorityService
from .evidence import EvidenceLedger
from .recovery import RecoveryManager
from .scenarios import run_all_scenarios


def _percentile(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * percentile))] if ordered else 0.0


def run_benchmark(iterations: int = 50) -> dict:
    if iterations < 1:
        raise ValueError("iterations must be positive")
    ledger = EvidenceLedger()
    authority = AuthorityService(b"benchmark-authority-key-1234")
    recovery = RecoveryManager(ledger, authority)
    envelope = authority.issue("benchmark", "alpha", "observe", 0, 100, 5, 2)
    checkpoint = recovery.create("benchmark", {"power": 100}, 0)
    operations = {
        "evidence_append_assess": lambda: (ledger.append("benchmark", f"subject.{len(ledger.records)}", "nominal"), ledger.assessment(f"subject.{len(ledger.records) - 1}")),
        "authority_issue_verify": lambda: authority.verify(envelope, "benchmark", "alpha", "observe", 0, 5, 2),
        "checkpoint_create_restore": lambda: (recovery.create("benchmark", {"power": 100}, ledger.tick), recovery.restore(checkpoint["checkpoint_id"])),
        "ten_scenario_suite": run_all_scenarios,
    }
    measurements = {}
    for name, operation in operations.items():
        count = max(1, iterations // 10) if name == "ten_scenario_suite" else iterations
        samples = []
        started = time.perf_counter()
        for _ in range(count):
            sample_started = time.perf_counter()
            operation()
            samples.append((time.perf_counter() - sample_started) * 1000)
        measurements[name] = {
            "iterations": count,
            "total_seconds": time.perf_counter() - started,
            "mean_ms": statistics.fmean(samples),
            "p95_ms": _percentile(samples, 0.95),
        }
    return {
        "methodology": "CPU-local logical-tick operations; no network, GPU, spacecraft, or physical actuation",
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "operations": measurements,
    }
