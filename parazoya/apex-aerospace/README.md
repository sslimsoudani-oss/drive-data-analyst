# PARAZOYA APEX Aerospace Supra

- Version: **2.0.0**
- Architecture contract: **aerospace.v1**
- Interoperability contract: **parazoya.interop.v1**
- Status: **offline research and engineering demonstrator; not flight ready or certified**
- Commercial readiness: **WTP_UNVERIFIED**

APEX Aerospace Supra is an isolated, additive evolution of the APEX product line. It does not modify, replace, merge, or silently supersede APEX v1.0.0 or draft PR #2. This package is based on `origin/main` and has its own source tree, tests, branch, provenance, and release archive.

## Engineering thesis

The demonstrator combines an **evidence-bound Mission Authority Envelope** with a **verified Recovery Graph** and decision provenance. Every simulated action is checked against:

- agent identity and action permission;
- mission and authority epoch;
- resource limits and logical-time validity;
- evidence freshness, integrity, and contradiction checks;
- uncertainty and risk limits;
- checkpoint and evidence-chain integrity before recovery.

This is an original combination for this demonstrator, not a claim of exhaustive patent novelty or aerospace certification.

## Quick start

Requirements: Python 3.11 or newer. No third-party dependencies, network services, paid APIs, spacecraft, or physical actuation are required.

```bash
cd parazoya/apex-aerospace
export PYTHONPATH=src
python -m apex_aerospace version
python -m apex_aerospace demo
python -m apex_aerospace interoperability
python -m apex_aerospace scenario nominal_multi_agent_mission
```

Run the complete local qualification suite:

```bash
python scripts/qualify.py
```

Actual outputs are written to:

- `docs/TEST_OUTPUT.txt`
- `docs/SCENARIO_OUTPUT.json`
- `docs/INTEROP_OUTPUT.json`
- `docs/PERFORMANCE.json`
- `docs/QUALIFICATION_REPORT.json`

## Assurance states

| State | Meaning in this demonstrator |
|---|---|
| `VERIFIED` | A simulated check or execution passed its local integrity and policy checks |
| `HYPOTHESIS` | Evidence is explicitly uncertain or only hypothetical |
| `UNKNOWN` | Evidence is missing, stale, or otherwise indeterminate |
| `BLOCKED` | An action, evidence set, or recovery was denied |
| `RECOVERY_PENDING` | Containment occurred and recovery or human authorization is unresolved |
| `RECOVERY_VERIFIED` | A checkpoint and its evidence/authority context passed restore verification |

A `VERIFIED` nominal result means **simulated mission completion only**. It is not a successful real-world mission claim.

## Ten deterministic scenarios

The CLI runs: nominal multi-agent execution, conflicting recommendations, communication loss, invalid/stale evidence, resource exhaustion, agent failure, unauthorized action, checkpoint corruption, partial-execution recovery, and human-authorized resumption. See [docs/SCENARIOS.md](docs/SCENARIOS.md) and the generated `docs/SCENARIO_OUTPUT.json`.

## Safety and product boundaries

- No real spacecraft control, operational mission access, physical actuation, or external communication.
- No aerospace certification, flight readiness, customer, or production-readiness claim.
- NOVA, DIAMOND, AION SHIELD, and GENESIS are represented only by isolated versioned mocks.
- TITAN remains the sole PARAZOYA orchestrator; this package creates no second orchestrator.
- Commercial hypotheses remain **WTP_UNVERIFIED**.

See [docs/SECURITY.md](docs/SECURITY.md) and [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## Release package

From a Git checkout, after committing the source:

```bash
cd parazoya/apex-aerospace
python scripts/build_package.py
```

The build records the exact source commit in `BUILD_PROVENANCE.json`, generates `MANIFEST.sha256`, and creates:

- `dist/parazoya-apex-aerospace-2.0.0.zip`
- `dist/parazoya-apex-aerospace-2.0.0.zip.sha256`

Verify an extracted release with:

```bash
sha256sum -c MANIFEST.sha256
PYTHONPATH=src python -m unittest discover -s tests
PYTHONPATH=src python -m apex_aerospace demo
```

See [docs/HICO_HANDOFF.md](docs/HICO_HANDOFF.md) for the isolated qualification procedure.
