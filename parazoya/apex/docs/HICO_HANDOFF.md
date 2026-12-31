# HICO Handoff Instructions

APEX is independently buildable and testable. HICO does not need to redo upstream research or reconstruct the package. HICO receives the ZIP only after GENESIS T24 protection and local integration are authorized by the operating conditions.

## 1. Integrity check

Extract `parazoya-apex-1.0.0.zip` into an isolated directory and run:

```bash
sha256sum -c MANIFEST.sha256
```

Also verify the archive against `dist/parazoya-apex-1.0.0.zip.sha256` when the archive and hash file are delivered together. Confirm `BUILD_PROVENANCE.json` contains the expected source commit and version.

## 2. Isolated copy

Use a fresh local copy. Do not modify the original source or prior product baseline. Keep APEX, NOVA, and DIAMOND source trees and commercial paths independent.

## 3. Environment check

Requirements: Python 3.11 or newer and standard-library modules only. No paid dependency, network service, HICO workload, or local GENESIS runtime is required for the upstream tests.

```bash
python --version
export PYTHONPATH=src
python -m apex version
```

Expected version output: `1.0.0`.

## 4. Reproduce tests

```bash
python scripts/qualify.py
```

Compare the new result with `docs/QUALIFICATION_REPORT.json` and `docs/TEST_OUTPUT.txt`. Timestamps and performance timings may differ; test counts, failures, errors, and demo checks should match.

## 5. Targeted fixes

If reproduction fails, record the exact command, Python version, platform, failing test, and diff. Apply only targeted fixes in the isolated copy and rerun the complete suite. Do not invent or suppress failing evidence.

## 6. Local qualification

Run the demo and inspect the recovery and approval scenarios:

```bash
PYTHONPATH=src python -m apex demo
PYTHONPATH=src python -m apex run "remember answer=42 && calculate 1/0" --allow-writes --approve-writes
```

Expected statuses include `completed` for ordinary read-only goals and `rolled_back` for the failed mutation scenario. Verify evidence and checkpoint hashes before accepting the result.

## 7. Delivery

After local authorization, package any targeted fixes with a new version, new provenance, new manifest, and new archive hash. Do not overwrite the original evidence or claim certification that was not performed.
