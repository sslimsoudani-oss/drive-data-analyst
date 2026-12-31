import platform
import statistics
import time
import tracemalloc

from . import __version__
from .runtime import FrontierRuntime
from .simulator import run_campaign_suite


def _nominal() -> str:
    runtime = FrontierRuntime(verification_mode="frontier").start()
    try:
        for task_id in ("sense", "analyze", "report"):
            result = runtime.execute_task(task_id)
            if result["status"] != "VERIFIED":
                raise RuntimeError(f"nominal benchmark failed at {task_id}")
        return runtime.report()["status"]
    finally:
        runtime.close()


def _verified_recovery() -> str:
    runtime = FrontierRuntime(verification_mode="frontier").start()
    try:
        runtime.execute_task("sense")
        runtime.state["agents"]["beta"] = "FAILED"
        runtime.execute_task("analyze")
        result = runtime.recover()
        if result["status"] != "RECOVERY_VERIFIED":
            raise RuntimeError("verified recovery benchmark failed")
        return result["status"]
    finally:
        runtime.close()


def _false_recovery_rejection() -> str:
    runtime = FrontierRuntime(verification_mode="frontier").start()
    try:
        runtime.execute_task("sense")
        runtime.state["agents"]["beta"] = "FAILED"
        runtime.execute_task("analyze")
        result = runtime.recover({"state_hash": "0" * 64})
        if result["status"] != "BLOCKED":
            raise RuntimeError("false recovery was not rejected")
        return result["status"]
    finally:
        runtime.close()


def _campaign_suite() -> str:
    result = run_campaign_suite()
    if not result["all_expected"]:
        raise RuntimeError("campaign suite benchmark failed")
    return "ALL_EXPECTED"


def _measure(function, iterations: int) -> dict:
    function()
    samples_ms = []
    peak_bytes = 0
    for _ in range(iterations):
        tracemalloc.start()
        started = time.perf_counter()
        function()
        elapsed_ms = (time.perf_counter() - started) * 1000
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        samples_ms.append(round(elapsed_ms, 4))
        peak_bytes = max(peak_bytes, peak)
    return {
        "samples_ms": samples_ms,
        "min_ms": min(samples_ms),
        "mean_ms": round(statistics.mean(samples_ms), 4),
        "median_ms": round(statistics.median(samples_ms), 4),
        "max_ms": max(samples_ms),
        "traced_peak_bytes": peak_bytes,
    }


def run_benchmark(iterations: int = 5) -> dict:
    if iterations < 1 or iterations > 100:
        raise ValueError("iterations must be between 1 and 100")
    scenarios = {
        "nominal_mission": _nominal,
        "verified_recovery": _verified_recovery,
        "false_recovery_rejection": _false_recovery_rejection,
        "full_campaign_suite": _campaign_suite,
    }
    measurements = {name: _measure(function, iterations) for name, function in scenarios.items()}
    return {
        "benchmark_schema": "parazoya.apex.frontier.benchmark.v1",
        "product_version": __version__,
        "methodology": {
            "warmup_runs": 1,
            "timed_runs": iterations,
            "clock": "time.perf_counter",
            "memory": "tracemalloc traced peak; not RSS or hardware isolation measurement",
            "environment": "local CPU, offline, Python standard library",
            "comparison": "reference models are separate; latency is not a safety claim",
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_count": __import__("os").cpu_count(),
        },
        "scenarios": measurements,
    }
