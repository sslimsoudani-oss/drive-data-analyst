# Performance Benchmark Methodology

The benchmark is CPU-local and offline. It uses Python `time.perf_counter` and reports mean and approximate p95 latency for:

- single-process verifier request/response;
- three-process quorum request/response;
- bounded model checking at depth three;
- the complete sixteen-campaign adversarial suite.

The default qualification run uses five iterations for primitive operations and one iteration for the full campaign suite. Results are environment-specific measurements, not real-time, capacity, flight, or production guarantees. No network, GPU, spacecraft, physical actuation, or external service is used.

Generated measurements are in `docs/PERFORMANCE.json`, produced by `python scripts/qualify.py` through `apex_continuity.benchmark.run_benchmark`.
