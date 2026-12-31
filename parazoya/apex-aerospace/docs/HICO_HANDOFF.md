# HICO Integration and Qualification Handoff

APEX Aerospace Supra is independently buildable and testable. HICO does not need to reconstruct the upstream research or product. The ZIP is handed off only after GENESIS T24 protection and local integration are authorized by the operating conditions.

## 1. Integrity check

Extract `parazoya-apex-aerospace-2.0.0.zip` into an isolated directory and run:

```bash
sha256sum -c MANIFEST.sha256
```

Verify the archive against `dist/parazoya-apex-aerospace-2.0.0.zip.sha256` when both are delivered together. Confirm `BUILD_PROVENANCE.json` contains the expected source commit and version `2.0.0`.

## 2. Isolated copy and environment

Use a fresh copy. Do not modify APEX v1.0.0, NOVA, DIAMOND, or their baselines. Requirements are Python 3.11 or newer and the standard library only.

```bash
export PYTHONPATH=src
python --version
python -m apex_aerospace version
```

Expected version output: `2.0.0`.

## 3. Reproduce tests and scenarios

```bash
python scripts/qualify.py
PYTHONPATH=src python -m unittest discover -s tests
PYTHONPATH=src python -m apex_aerospace demo
PYTHONPATH=src python -m apex_aerospace interoperability
```

Compare results with `docs/QUALIFICATION_REPORT.json`, `docs/TEST_OUTPUT.txt`, and `docs/SCENARIO_OUTPUT.json`. Timestamps and performance timings may differ; test counts, failures, errors, scenario statuses, and contract checks should match.

## 4. Targeted fixes

Record the exact command, environment, failing test or scenario, and diff. Apply only targeted fixes in the isolated copy and rerun the complete suite. Do not suppress failures or invent successful mission outcomes.

## 5. Local qualification and delivery

Verify all six assurance states, checkpoint corruption blocking, authority-epoch rejection, and human-authorized resumption. After authorization, create a new version, source commit, provenance file, manifest, and archive hash for any targeted fixes. Do not overwrite the original evidence or claim certification.
