# APEX Aerospace Supra Security and Threat Model

## Scope

The demonstrator is an offline simulation. Its security controls are engineering reference patterns, not a certified aerospace security architecture.

## Threats and controls

| Threat | Control | Evidence |
|---|---|---|
| Unauthorized agent or action | Mission/agent/action binding in authority envelope | Unauthorized-action scenario and authority tests |
| Modified authority envelope | HMAC-SHA256 verification | Authority tamper tests |
| Expired or excess authority | Issue/expiry ticks and power/data limits | Expiry and resource-envelope tests |
| Stale or missing evidence | Logical-time TTL and `UNKNOWN` assessment | Stale-evidence scenario |
| Contradictory agent evidence | Fresh-value comparison and `BLOCKED` assessment | Conflict scenario and resolver tests |
| Hypothetical or uncertain evidence | Explicit `HYPOTHESIS` state and uncertainty threshold | Hypothesis and uncertainty tests |
| Tampered evidence | Payload, record, and chain hash verification | Invalid-evidence scenario and tamper tests |
| Checkpoint corruption | State and checkpoint hash verification before restore | Checkpoint-corruption scenario |
| Unauthorized authority restoration | Authority epoch equality check during recovery | Epoch-rotation fault-injection test |
| Agent or communication failure | Safe hold, diagnosis, `RECOVERY_PENDING` | Agent-failure and communication-loss scenarios |
| Resource exhaustion | Resource checks and blocked execution | Resource-exhaustion scenario |
| Unresolved cross-agent conflict | No silent selection; `BLOCKED` escalation | Conflict scenario and resolver tests |
| Human authorization bypass | Explicit approval required for resume | Human-intervention scenario and denial test |

## Residual risks

- The demonstration HMAC key is public and must not be used as a production credential.
- Hash chains do not provide digital signatures, trusted timestamps, or protection against complete log rewriting.
- Logical ticks are deterministic simulation time, not trusted mission time.
- Checkpoints are process-local and unencrypted.
- The runtime has no real execution sandbox, wall-clock timeout, secure key distribution, or multi-process concurrency control.
- Human approval is a local boolean callback; a real system needs authenticated identity, policy, and audit integration.
- No aerospace security certification or flight readiness is claimed.

## Safety statement

There is no real spacecraft control, operational mission access, physical actuation, or external communication. NOVA advisory-only and no-actuation constraints remain unchanged.
