# HICO Integration and Qualification Handoff

APEX Mission Continuity is independently buildable and testable. HICO does not need to reconstruct upstream research or the product. The ZIP is handed off only after GENESIS T24 protection and local integration are authorized by the operating conditions.

## 1. Integrity check

Extract `parazoya-apex-continuity-3.0.0.zip` into an isolated directory and run:

```bash
sha256sum -c MANIFEST.sha256
```

Verify the archive against `dist/parazoya-apex-continuity-3.0.0.zip.sha256` when both are delivered together. Confirm `BUILD_PROVENANCE.json` contains the expected source commit and version `3.0.0`.

## 2. Isolated environment

Use a fresh copy. Do not modify APEX v1.0.0, APEX Aerospace, NOVA, DIAMOND, or their baselines. Requirements are Python 3.11 or newer and the standard library only.

```bash
export PYTHONPATH=src
python --version
python -m apex_continuity version
```

Expected version output: `3.0.0`.

## 3. Reproduce verification

```bash
python scripts/qualify.py
PYTHONPATH=src python -m unittest discover -s tests
PYTHONPATH=src python -m apex_continuity invariants
PYTHONPATH=src python -m apex_continuity demo
PYTHONPATH=src python -m apex_continuity converge
PYTHONPATH=src python -m apex_continuity compare
PYTHONPATH=src python -m apex_continuity interoperability
```

Compare results with `docs/QUALIFICATION_REPORT.json` and the generated campaign, convergence, invariant, comparison, interoperability, and performance outputs. Timestamps and latency measurements may differ; test counts, expected campaign outcomes, invariant violations, and contract checks should match.

## 4. Targeted fixes

Record the exact command, environment, failing test or campaign, and diff. Apply only targeted fixes in the isolated copy and rerun the complete suite. Do not suppress failures or invent successful mission outcomes.

## 5. Local qualification and delivery

Verify process isolation, quorum disagreement handling, verifier unavailability, stale epoch rejection, false recovery rejection, failure preservation, and every convergence failure transition. After authorization, create a new version, source commit, provenance file, manifest, and archive hash for any targeted fixes. Do not overwrite original evidence or claim certification.
