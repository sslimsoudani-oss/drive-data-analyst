# APEX Aerospace Supra Interfaces

- Architecture contract: **aerospace.v1**
- Interoperability contract: **parazoya.interop.v1**

## Versioned schemas

| Contract | Schema |
|---|---|
| Evidence record v1 | `schemas/evidence-record.v1.schema.json` |
| Authority envelope v1 | `schemas/authority-envelope.v1.schema.json` |
| Checkpoint v1 | `schemas/checkpoint.v1.schema.json` |
| Decision record v1 | `schemas/decision-record.v1.schema.json` |
| Scenario report v1 | `schemas/scenario-report.v1.schema.json` |
| Interoperability envelope v1 | `schemas/interoperability-envelope.v1.schema.json` |

The included validator supports the JSON Schema features used by these files. External consumers should use a complete JSON Schema validator for independent conformance testing.

## CLI and scenario interface

```bash
PYTHONPATH=src python -m apex_aerospace demo
PYTHONPATH=src python -m apex_aerospace scenario loss_of_communication
PYTHONPATH=src python -m apex_aerospace interoperability
```

Scenario reports contain mission ID, simulation marker, final status, checks, final twin state, evidence records and verification, decision provenance, recovery graph, and authority epoch. Logical ticks make freshness and expiry tests deterministic; they are not trusted wall-clock timestamps.

## Interoperability mocks

| Product | Contract | Payload |
|---|---|---|
| NOVA | `nova.observation.v1` | Mission, subject, value, observation tick, uncertainty |
| DIAMOND | `diamond.evidence_obligation.v1` | Evidence obligation, required status, record hash, recovery requirement |
| AION SHIELD | `aionshield.trust_decision.v1` | Trust status, evidence hash, least-authority policy marker |
| GENESIS-style | `apex.aerospace.decision.v1` | CloudEvents-style decision envelope with adapter and contract versions |

Adapters reject unsupported contract or adapter versions. These are isolated mocks and reproducible contracts, not live integrations or modifications to NOVA, DIAMOND, AION SHIELD, or GENESIS baselines.

## Versioning policy

- Additive optional fields may remain within a major contract version.
- Required-field or semantic changes require a new contract version.
- Adapters must declare both contract and adapter versions and reject unknown versions.
- Product teams may share interface patterns but must not assume source-tree or baseline compatibility.

## Security interface note

Authority envelopes use HMAC-SHA256 with a caller-supplied key. The demonstrator uses a public test key for reproducibility. Evidence and decision hashes provide integrity checking, not digital signatures or trusted timestamps.
