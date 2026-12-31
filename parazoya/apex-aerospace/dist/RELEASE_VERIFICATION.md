# APEX Aerospace Supra — Release Verification

- Archive: `parazoya-apex-aerospace-2.0.0.zip`
- Archive SHA-256: `5625dd377857b4f710c132bab6685324fb4a378dde257c0146f9713d2e3a2c7d`
- Source commit: `c683de7c62a75a4ef1999412c9ed6e54ffd6c208`

## Isolated extraction results

- ZIP integrity: passed; 60 files extracted.
- `sha256sum -c MANIFEST.sha256`: 59 entries passed.
- `PYTHONPATH=src python -m unittest discover -s tests`: 59 tests passed, 0 failures, 0 errors.
- `PYTHONPATH=src python -m apex_aerospace demo`: `all_expected: true`; 10 scenarios passed.
- `PYTHONPATH=src python -m apex_aerospace interoperability`: `all_expected: true`; 4 contract mocks passed.
- `python scripts/qualify.py`: 59 tests passed; 10 scenarios passed; all six assurance states observed.

## Scope

These are offline simulated demonstrator results. No real spacecraft control, operational mission access, physical actuation, aerospace certification, flight readiness, or commercial validation is claimed. Commercial readiness remains `WTP_UNVERIFIED`.
