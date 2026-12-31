# Versioned API and interoperability contracts

## Contract set

- Product version: `4.0.0`
- Architecture contract: `frontier.v1`
- Interoperability adapter: `parazoya.frontier.interop.v1`
- Schema set: `frontier.contracts.v1`

The schemas in `schemas/` are JSON Schema draft 2020-12 documents. The included standard-library validator supports the types, required properties, enums, numeric bounds, string patterns, arrays, and additional-property checks used by this package. It is not a general JSON Schema implementation.

| Schema | Contracted object |
|---|---|
| `mission-definition.v1` | Synthetic mission state and task graph |
| `evidence-record.v1` | Hash-chained evidence record |
| `authority-envelope.v1` | Bounded authority envelope |
| `trust-decision.v1` | Independent verifier decision and attestation |
| `recovery-proof.v1` | Recovery proof obligations |
| `interop-envelope.v1` | Versioned interoperability envelope |
| `campaign-report.v1` | Executed campaign report |

Run `PYTHONPATH=src python -m apex_frontier schemas` for the schema SHA-256 manifest.

## Python entry points

```python
from apex_frontier.runtime import FrontierRuntime
from apex_frontier.simulator import run_campaign
from apex_frontier.convergence import run_convergence_chain

runtime = FrontierRuntime(verification_mode="frontier").start()
try:
    result = runtime.execute_task("sense")
finally:
    runtime.close()
```

The CLI is the stable offline entry point:

```bash
PYTHONPATH=src python -m apex_frontier demo
PYTHONPATH=src python -m apex_frontier campaign normal_execution
PYTHONPATH=src python -m apex_frontier convergence-suite
```

## Cross-product contracts

| Contract | Producer mock | Consumer meaning |
|---|---|---|
| `nova.observation.v1` | NOVA physical observation mock | Synthetic observation with mission, subject, value, tick, and uncertainty |
| `diamond.evidence_obligation.v1` | DIAMOND evidence obligation mock | Required verified status and recovery obligation for a record |
| `apex.plan.v1` | APEX plan mock | Mission ID and remaining task IDs |
| `aionshield.trust_decision.v1` | AION SHIELD trust-decision mock | Least-authority policy and evidence hash |
| `apex.continuity.event.v1` | GENESIS CloudEvent-shaped mock | Versioned event envelope; no GENESIS runtime dependency |

These contracts require adapters at real product boundaries. They do not imply source compatibility, shared source trees, merged baselines, or a second orchestrator. TITAN remains the sole PARAZOYA orchestrator.

## Failure behavior

Unsupported adapter versions, missing required fields, invalid hashes, stale evidence, conflicting evidence, insufficient trust, objective violations, and incomplete recovery proofs produce explicit rejection or restriction records. A verifier unavailable without quorum leaves recovery pending or blocked; it never silently grants authority.
