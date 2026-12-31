# HICO integration and qualification handoff

## Handoff scope

This package is upstream, offline, and independently reproducible. HICO should perform integrity checking and isolated reproduction; it should not reconstruct the research or product. Do not request or trigger local HICO workloads during GENESIS T24 or without explicit operating authorization.

## Package contents

- Executable standard-library Python source under `src/apex_frontier`.
- Seven versioned schemas under `schemas`.
- Deterministic tests under `tests`.
- Actual qualification logs and reports under `evidence/qualification`.
- Offline Mission Command Center under `examples`.
- Architecture, security, differentiation, standards, market, limitations, API, and demo documentation under `docs`.
- `BUILD_PROVENANCE.json`, `SHA256SUMS.txt`, and the release ZIP under `dist` in the repository delivery.

## Local process

1. **INTEGRITY CHECK**: verify the ZIP SHA-256 and every `SHA256SUMS.txt` entry after extraction.
2. **ISOLATED COPY**: extract into a new directory; do not overwrite the source baseline.
3. **ENVIRONMENT CHECK**: confirm Python 3.10+ and standard-library-only operation.
4. **REPRODUCE TESTS**: run the commands below and compare actual outcomes.
5. **TARGETED FIXES**: record any fix as a separately versioned change; do not silently alter the release.
6. **LOCAL QUALIFICATION**: perform the operating organization's independent review and qualification.
7. **DELIVERY**: authorize delivery separately; this package does not authorize deployment or actuation.

## Commands

```bash
# From the extracted package root
sha256sum -c SHA256SUMS.txt
export PYTHONPATH=src
python -m unittest discover -s tests -v
python -m apex_frontier campaign-suite
python -m apex_frontier convergence-suite
python -m apex_frontier interop
python -m apex_frontier model-check --depth 4
python scripts/verify_release.py --archive dist/parazoya-apex-frontier-4.0.0.zip
```

If the ZIP is outside the extracted tree, pass its actual path to `verify_release.py` and choose an external output path. The verifier writes an isolated test log, command results, manifest result, and archive-unchanged result.

## Expected evidence

The upstream qualification reports 43 passing tests, 17 expected campaigns, seven expected convergence failure variants, five interoperability mocks, and zero violations in the depth-4 bounded model check. These are upstream results, not HICO independent qualification. HICO must record its own actual results and failures.

## Safety and provenance

No spacecraft control, physical actuation, operational mission access, external deployment, or customer contact is authorized by this handoff. Preserve product identities and PR baselines. Report any mismatch, failed test, unavailable check, or security assumption explicitly.
