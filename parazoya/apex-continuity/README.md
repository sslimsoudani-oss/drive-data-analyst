# PARAZOYA APEX Mission Continuity

- Version: **3.0.0**
- Architecture contract: **continuity.v1**
- Interoperability contract: **parazoya.continuity.interop.v1**
- Status: **offline research and engineering demonstrator; not flight ready or certified**
- Commercial readiness: **WTP_UNVERIFIED**

APEX Mission Continuity is a new isolated product evolution. It preserves APEX v1.0.0, APEX Aerospace, draft PRs #2 and #3, and all other product baselines. This package is based on `origin/main` and does not merge or rewrite any previous delivery.

## Core mechanism

**Quorum-Verified Mission Continuity (QVCA)** combines:

- monotonic authority epochs, revocation, and stale-authority rejection;
- independent OS-process verifiers with separate keys and state;
- a matching 2-of-3 decision quorum for recovery and post-fault actions;
- recovery proof obligations, causal evidence checks, and evidence quarantine;
- fail-closed restriction when verification or quorum is unavailable;
- append-only failure, decision, and authority traces.

The mission process cannot certify its own recovery. A valid local recovery in the reference baseline is explicitly distinguished from independent quorum-verified recovery.

## Quick start

Requirements: Python 3.11 or newer. No third-party dependencies, network services, paid APIs, spacecraft, or physical actuation are required.

```bash
cd parazoya/apex-continuity
export PYTHONPATH=src
python -m apex_continuity version
python -m apex_continuity invariants
python -m apex_continuity campaign normal_execution
python -m apex_continuity interoperability
python -m apex_continuity demo
python -m apex_continuity converge
python -m apex_continuity compare
```

Run the complete local qualification suite:

```bash
python scripts/qualify.py
```

Actual outputs are written to `docs/TEST_OUTPUT.txt`, `docs/CAMPAIGN_OUTPUT.json`, `docs/CONVERGENCE_OUTPUT.json`, `docs/COMPARATIVE_OUTPUT.json`, `docs/INVARIANT_OUTPUT.json`, `docs/INTEROP_OUTPUT.json`, `docs/PERFORMANCE.json`, and `docs/QUALIFICATION_REPORT.json`.

## Assurance levels

- **Executable tests:** unit, integration, fault-injection, process-boundary, campaign, and convergence tests.
- **Bounded model checking:** exhaustive transition sequences up to the configured depth; not a formal proof.
- **Process-isolated verification:** separate OS processes with separate keys and state; not hardware isolation or safety-computer independence.

## Safety and product boundaries

- No real spacecraft control, operational mission access, physical actuation, or external communication.
- No aerospace certification, flight readiness, customer, partnership, or production-readiness claim.
- NOVA, DIAMOND, AION SHIELD, APEX, and GENESIS are represented only by isolated versioned mocks.
- TITAN remains the sole PARAZOYA orchestrator; this package creates no second global orchestrator.
- Commercial hypotheses remain **WTP_UNVERIFIED**.

See `docs/SECURITY.md`, `docs/INDEPENDENT_VERIFICATION.md`, and `docs/LIMITATIONS.md`.

## Release package

From a Git checkout, after committing the source:

```bash
cd parazoya/apex-continuity
python scripts/build_package.py
```

The build records the exact source commit in `BUILD_PROVENANCE.json`, generates `MANIFEST.sha256`, and creates:

- `dist/parazoya-apex-continuity-3.0.0.zip`
- `dist/parazoya-apex-continuity-3.0.0.zip.sha256`
- `dist/RELEASE_VERIFICATION.md`

Verify an extracted release with:

```bash
sha256sum -c MANIFEST.sha256
PYTHONPATH=src python -m unittest discover -s tests
PYTHONPATH=src python -m apex_continuity demo
PYTHONPATH=src python -m apex_continuity converge
```

See `docs/HICO_HANDOFF.md` for the isolated qualification procedure.
