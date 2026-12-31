# APEX Mission Continuity Interfaces

- Architecture contract: **continuity.v1**
- Interoperability contract: **parazoya.continuity.interop.v1**

## Versioned schemas

| Contract | Schema |
|---|---|
| Evidence record v1 | `schemas/evidence-record.v1.schema.json` |
| Authority envelope v1 | `schemas/authority-envelope.v1.schema.json` |
| Checkpoint v1 | `schemas/checkpoint.v1.schema.json` |
| Timeline event v1 | `schemas/timeline-event.v1.schema.json` |
| Verifier decision v1 | `schemas/verifier-decision.v1.schema.json` |
| Campaign report v1 | `schemas/campaign-report.v1.schema.json` |
| Interoperability envelope v1 | `schemas/interoperability-envelope.v1.schema.json` |
| Run manifest v1 | `schemas/run-manifest.v1.schema.json` |

The included validator supports the JSON Schema features used by these files. External consumers should use a complete JSON Schema validator for independent conformance testing.

## CLI

```bash
PYTHONPATH=src python -m apex_continuity demo
PYTHONPATH=src python -m apex_continuity campaign oracle_disagreement
PYTHONPATH=src python -m apex_continuity converge
PYTHONPATH=src python -m apex_continuity compare
PYTHONPATH=src python -m apex_continuity invariants
PYTHONPATH=src python -m apex_continuity interoperability
```

Campaign reports include complete event timelines, authority-state traces, evidence records, verifier responses, final simulated state, seeds, and checks.

## Verifier protocol

The mission process launches `apex_continuity.verifier_service` as separate OS processes and exchanges JSON lines over pipes. Request types include `continuity`, `epoch_update`, `revoke_agent`, `fault_inject`, `export`, and `shutdown`. Decisions include a shared decision hash and per-verifier attestation.

## Interoperability mocks

| Product | Contract |
|---|---|
| APEX | `apex.plan.v1` |
| NOVA | `nova.observation.v1` |
| DIAMOND | `diamond.evidence_obligation.v1` |
| AION SHIELD | `aionshield.trust_decision.v1` |
| GENESIS-style | `apex.continuity.event.v1` |

Adapters reject unsupported contract or adapter versions. These are isolated mocks, not live integrations or modifications to product baselines.

## Versioning policy

- Additive optional fields may remain within a major contract version.
- Required-field or semantic changes require a new contract version.
- Adapters must declare contract and adapter versions and reject unknown versions.
- Product teams may share interface patterns but must not assume source-tree or baseline compatibility.
