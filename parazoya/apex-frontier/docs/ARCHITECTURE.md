# Frontier 4.0.0 architecture

## Purpose and boundary

APEX Frontier is an offline aerospace-inspired mission intelligence and assurance demonstrator. It implements a deterministic three-task mission, dependency-aware replanning, multi-agent recommendation handling, adaptive authority restrictions, independent OS-process verification, and verified recovery. It does not contain a general AI planner, spacecraft control, actuation, or operational mission interface.

Architecture contract: `frontier.v1`  
Interoperability contract: `parazoya.frontier.interop.v1`

## Components

- `runtime.py`: mission state, task graph, authority envelopes, checkpoints, recovery, replanning, human resumption, and reports.
- `adaptive.py`: six trust dimensions, phase/recovery ceilings, authority-increase conditions, and mission-objective predicates.
- `oracle.py` and `verifier_service.py`: independent decision logic in separate Python OS processes.
- `cluster.py`: 2-of-3 decision-hash quorum with per-verifier HMAC verification, process lifecycle, revocation, epoch rotation, and fault injection.
- `authority.py`: HMAC demo authority envelopes with mission, agent, action, epoch, tick, and resource bounds.
- `ledger.py`: hash-chained evidence records, TTL assessment, contradiction detection, replay detection, and quarantine.
- `timeline.py`: hash-chained decision events and authority-state trace.
- `simulator.py`: 17 seeded adversarial campaigns and expected outcomes.
- `convergence.py`: NOVA/DIAMOND/APEX/AION SHIELD/GENESIS mock chain and seven transition-failure variants.
- `invariants.py`: ten machine-checkable invariant predicates and bounded state-space exploration.
- `contracts.py` and `schemas/`: seven versioned JSON schemas with a standard-library validator.
- `ui.py`: offline Mission Command Center and evidence-dossier export.
- `benchmark.py`: measured CPU and traced-memory samples.
- `scripts/`: qualification, packaging, and isolated-release verification.

## Decision flow

1. The runtime validates the mission definition and issues bounded authority envelopes.
2. Evidence is appended as a hash-chained record with an observation tick and TTL.
3. Fault detection occurs before adaptive gating so failures remain visible.
4. The runtime checks dependencies, authority, agent health, communication, resources, objectives, and adaptive trust.
5. In `frontier` and `single` modes, every executed task proof is sent to independent verifier processes; `continuity` mode requests them when continuity is required.
6. Verifiers evaluate evidence-chain integrity, state/hash consistency, epoch, clock, sensor expectations, objectives, adaptive trust, and recovery obligations.
7. A decision quorum is formed only over identical shared decision payloads; per-verifier attestations remain separate.
8. Recovery restores a checkpoint only after quorum approval. Original failure and rejected-verification records remain in history.
9. Replanning and resumption occur only after `RECOVERY_VERIFIED`; each subsequent action is checked again.

## Verification modes

| Mode | Purpose | Recovery independence | Adaptive/objective gates |
|---|---|---|---|
| `none` | Reference without checks | No; self-certified | No |
| `local` | Reference with local checks | No; self-certified | No independent quorum |
| `continuity` | Fixed quorum reference | Yes, OS processes | No adaptive/objective gates |
| `single` | One adaptive verifier process | Yes, one process | Yes |
| `frontier` | Three-process 2-of-3 quorum | Yes, quorum | Yes |

The modes are reference models for comparison. They are not historical APEX v1.0, Aerospace Supra, or Continuity binaries.

## Assurance states

The implementation uses `VERIFIED`, `HYPOTHESIS`, `UNKNOWN`, `BLOCKED`, `RECOVERY_PENDING`, and `RECOVERY_VERIFIED` where applicable. A restricted authority level is also visible in authority traces. No scenario is assigned a successful outcome unless the executed checks support it.

## Independence boundary

Verifier separation is process separation on one host. All processes share the host, proof data, and demo key material pattern. This is **not** hardware isolation, safety-computer independence, or a common-mode-failure-proof trust architecture. Production key management would require separate credentials, secure storage, rotation, revocation, and operational procedures.

## Interoperability

The adapter emits versioned envelopes for:

- `apex.plan.v1`
- `nova.observation.v1`
- `diamond.evidence_obligation.v1`
- `aionshield.trust_decision.v1`
- `apex.continuity.event.v1` through a GENESIS CloudEvent-shaped mock

These are isolated mocks. They do not modify NOVA, DIAMOND, AION SHIELD, GENESIS, or their baselines. TITAN remains the sole PARAZOYA orchestrator.
