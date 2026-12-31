# APEX Mission Continuity — Release Verification

- Archive: `parazoya-apex-continuity-3.0.0.zip`
- Archive SHA-256: `fd357efed0379d402774eb5c453a6ab0d91ed2780782722944cae7a4cc8e3016`
- Source commit: `e3d39a06666055ea3e58754454f6a9ca572b8db9`
- Verification command: `python scripts/verify_release.py dist/parazoya-apex-continuity-3.0.0.zip`

## Isolated extraction results

- ZIP integrity: passed; 71 files extracted.
- `MANIFEST.sha256`: 70 entries passed.
- Unit, integration, property, and fault-injection tests: 35 passed, 0 failures, 0 errors.
- Adversarial campaigns: 16 passed with expected outcomes.
- Convergence chain: nominal chain passed; all 7 failure variants stopped or remained blocked as expected.
- Bounded model checking: 30,940 sequences and 121,186 states checked at depth 4; 0 violations. This is bounded model checking, not a formal proof.
- Interoperability mocks: 5 contracts passed.
- Full `scripts/qualify.py`: passed from the isolated extraction.

## Scope

These are offline simulated demonstrator results. Verifier processes are separate OS processes, not hardware-isolated safety computers. No real spacecraft control, operational mission access, physical actuation, aerospace certification, flight readiness, or commercial validation is claimed. Commercial readiness remains `WTP_UNVERIFIED`.
