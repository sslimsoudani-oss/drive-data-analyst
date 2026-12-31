# APEX Mission Continuity Security and Threat Model

## Assets and adversaries

Assets are mission authority, evidence integrity, recovery state, verifier independence, and provenance. Adversaries include compromised agents, false sensors, replay attacks, stale messages, clock skew, network partitions, verifier crashes, oracle disagreement, checkpoint corruption, key rotation, and common-mode failures.

## Controls

| Threat | Control | Evidence |
|---|---|---|
| Unauthorized agent/action | Mission/agent/action/resource/time/epoch envelope verification | Unauthorized and compromised-agent campaigns |
| False or stale evidence | Hash chain, TTL, contradiction, uncertainty, and independent oracle checks | False-sensor, stale-evidence, bias campaigns |
| Replay and rollback | Record IDs, causal parents, replay detection, monotonic epochs | Replay and key-rotation campaigns |
| Self-certified recovery | Independent OS-process oracle and matching quorum | False-recovery and self-certification tests |
| Verifier unavailability | Fail-closed restriction and `RECOVERY_PENDING` | Partition and post-recovery tests |
| Oracle disagreement | Matching decision-hash quorum requirement | Oracle-disagreement campaign |
| Checkpoint corruption | State/checkpoint/evidence hash verification | Checkpoint-corruption campaign |
| Failure erasure | Append-only timeline, failure IDs, causal evidence | Concurrent and repeated-recovery campaigns |
| Human authorization bypass | Explicit approval plus independent recovery | Human-intervention campaign |

## Residual risks

- All verifier processes share a host, OS, and source tree; common-mode compromise is possible.
- Demonstration HMAC keys are public. The mission authority key is shared with envelope verifiers; production key management is not implemented.
- Hash chains are not digital signatures or trusted timestamps.
- Logical ticks are simulated time; no trusted clock or real-time deadline is provided.
- Checkpoints and evidence are process-local and unencrypted.
- Bounded model checking covers only the modeled transition system and depth; it is not a formal proof.
- No hardware isolation, safety-computer independence, aerospace certification, or flight readiness is claimed.

## Safety statement

There is no real spacecraft control, operational mission access, physical actuation, or external communication. Product baselines and NOVA no-actuation constraints remain unchanged.
