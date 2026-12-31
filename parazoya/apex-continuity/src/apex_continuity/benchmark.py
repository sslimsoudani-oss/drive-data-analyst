import platform
import statistics
import time

from .invariants import bounded_model_check
from .runtime import ContinuityRuntime
from .simulator import run_campaign_suite


def _percentile(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * percentile))] if ordered else 0.0


def _measure(operation, iterations: int) -> dict:
    samples = []
    started = time.perf_counter()
    for _ in range(iterations):
        sample_started = time.perf_counter()
        operation()
        samples.append((time.perf_counter() - sample_started) * 1000)
    return {
        "iterations": iterations,
        "total_seconds": time.perf_counter() - started,
        "mean_ms": statistics.fmean(samples),
        "p95_ms": _percentile(samples, 0.95),
    }


def run_benchmark(iterations: int = 5) -> dict:
    if iterations < 1:
        raise ValueError("iterations must be positive")
    single = ContinuityRuntime(verification_mode="single").start()
    quorum = ContinuityRuntime(verification_mode="quorum").start()
    try:
        single_proof = single._proof()
        quorum_proof = quorum._proof()
        operations = {
            "single_process_verification": lambda: single.cluster.request_continuity(single_proof),
            "quorum_process_verification": lambda: quorum.cluster.request_continuity(quorum_proof),
            "bounded_model_check_depth_3": lambda: bounded_model_check(3),
            "adversarial_campaign_suite": lambda: run_campaign_suite(),
        }
        measurements = {name: _measure(operation, 1 if name == "adversarial_campaign_suite" else iterations) for name, operation in operations.items()}
    finally:
        single.close()
        quorum.close()
    return {
        "methodology": "CPU-local OS-process IPC and deterministic simulation; no network, GPU, spacecraft, or physical actuation",
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "operations": measurements,
    }
