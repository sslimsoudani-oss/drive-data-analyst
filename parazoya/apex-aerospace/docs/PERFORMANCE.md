# Performance Benchmark Methodology

The benchmark is CPU-local, offline, and deterministic in its inputs. It uses Python `time.perf_counter` and reports mean and approximate p95 latency for:

- evidence append and assessment;
- authority issue/verify;
- checkpoint create/restore;
- the complete ten-scenario suite.

The default qualification run uses 50 iterations for primitive operations and 5 iterations for the full scenario suite. Results are environment-specific measurements, not capacity, real-time, flight, or production guarantees. No network, GPU, spacecraft, physical actuation, or external service is used.

Generated measurements are in `docs/PERFORMANCE.json`, produced by `python scripts/qualify.py` through `apex_aerospace.benchmark.run_benchmark`.
