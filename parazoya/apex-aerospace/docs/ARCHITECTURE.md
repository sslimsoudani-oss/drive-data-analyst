# APEX Aerospace Supra Architecture

## Purpose and boundary

APEX Aerospace Supra is a deterministic, offline mission-intelligence and assurance demonstrator. It simulates a small multi-agent mission and injects faults to test policy, evidence, recovery, and human-authorization behavior. It is not a flight software system and has no physical interface.

## Components

| Component | Responsibility |
|---|---|
| `runtime.MissionRuntime` | Shared mission lifecycle, evidence gates, authority checks, execution, recovery, replanning, and human resumption |
| `planning.MissionPlanner` | Deterministic hierarchical task decomposition and dependency-ready replanning |
| `planning.ConflictResolver` | Cross-agent recommendation consensus and contradiction handling |
| `planning.RiskAdaptiveExecutionController` | Uncertainty/resource/communication risk scoring and safe gating |
| `evidence.EvidenceLedger` | Logical-time evidence freshness, validity, contradiction detection, uncertainty propagation, and hash chaining |
| `authority.AuthorityService` | HMAC-bound mission/agent/action/resource/time/epoch authority envelopes |
| `twin.MissionTwin` | Simulated spacecraft resources, agents, communication, modes, and injected faults |
| `recovery.RecoveryManager` | Checkpoint integrity, recovery graph, evidence-head checks, and authority-epoch enforcement |
| `provenance.DecisionProvenanceGraph` | Hash-chained explainable decision history |
| `adapters.InteropAdapter` | Isolated NOVA, DIAMOND, AION SHIELD, and GENESIS-style contract mocks |
| `scenarios` | Ten reproducible mission/assurance scenarios using the shared runtime |

## Execution flow

```text
Mission definition
  -> deterministic plan
  -> evidence obligation assessment
  -> authority envelope verification
  -> risk-adaptive gate
  -> simulated twin execution
  -> evidence record + decision provenance node
  -> fault containment / recovery graph / human escalation as required
```

Tasks have explicit dependencies, agents, actions, resource costs, communication requirements, and evidence subjects. The planner produces a topological order and can return dependency-ready remaining tasks after execution or recovery.

## Signature mechanism

### Evidence-bound Mission Authority Envelope

An envelope binds mission ID, agent ID, action, authority epoch, issue/expiry ticks, maximum power, and maximum data. A caller-supplied HMAC-SHA256 key detects modification. Verification also checks mission, agent, action, epoch, revocation, time, and resource limits.

The demonstration key is public test material. Production use would require a managed key hierarchy, hardware-backed keys where appropriate, revocation distribution, and independent security review.

### Verified Recovery Graph

Each checkpoint contains mission state, state hash, evidence head, authority epoch, and checkpoint hash. Recovery proceeds through `RECOVERY_PENDING` and succeeds only as `RECOVERY_VERIFIED` when:

1. checkpoint state and checkpoint hashes verify;
2. the checkpoint evidence head remains in a valid evidence chain;
3. the checkpoint authority epoch equals the current epoch.

A corrupted checkpoint or rotated authority epoch is rejected. This prevents unauthorized authority restoration after recovery.

### Evidence and decision obligations

Each task declares an evidence subject. Missing, stale, contradictory, tampered, blocked, or excessively uncertain evidence prevents execution. Evidence assessments propagate maximum uncertainty. Decision nodes record the evidence status, authority hash, risk score, result, and evidence hash.

## Assurance states

`VERIFIED`, `HYPOTHESIS`, `UNKNOWN`, `BLOCKED`, `RECOVERY_PENDING`, and `RECOVERY_VERIFIED` are explicit values in evidence, decision, recovery, and scenario reports. The scenario suite exercises all six states.

## Digital twin and fault model

The twin tracks power, data, thermal state, communication, sensor uncertainty, agent health, mode, and completed tasks. Injected faults cover communication loss, agent failure, resource exhaustion, sensor uncertainty, unauthorized authority changes, stale/tampered evidence, and checkpoint corruption. All actions are simulations.

## Non-goals

No real spacecraft control, operational access, actuation, live cloud dependency, model inference, aerospace certification, or flight-readiness claim is included. See `docs/LIMITATIONS.md`.
