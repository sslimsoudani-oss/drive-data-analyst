# APEX Architecture

## Overview

APEX implements a bounded observe-plan-act-verify loop for deterministic local goals. The runtime is deliberately small and auditable: a planner translates a restricted goal language into tool calls, a policy engine authorizes each call, tools execute locally, evidence is appended to a hash chain, and recovery can restore a verified memory snapshot.

```text
Goal
  -> Planner
  -> Policy engine -> Approver (writes only)
  -> Tool registry -> Local tools
  -> Memory store
  -> Evidence log
  -> Recovery manager
```

## Components

| Component | Responsibility |
|---|---|
| `apex.engine.ApexEngine` | Run lifecycle, step records, status transitions, rollback orchestration |
| `apex.engine.plan_goal` | Restricted deterministic goal parser |
| `apex.policy.PolicyEngine` | Allowlist, write policy, argument limits, approval requirement |
| `apex.tools.ToolRegistry` | Local tool registration and invocation boundaries |
| `apex.memory.MemoryStore` | JSON values, validation, optional atomic persistence |
| `apex.evidence.EvidenceLog` | Sequence-numbered hash-chained events |
| `apex.recovery.RecoveryManager` | Checkpoint creation and verified restore |
| `apex.contracts` | Schema validation and GENESIS-style adapter |
| `apex.cli` | Local command-line entry point |

## Run lifecycle

1. Create a run identifier and append `run.started`.
2. Create a pre-run checkpoint when rollback is enabled.
3. Parse the goal into planned steps.
4. For each step, evaluate policy and, for writes, request approval.
5. Invoke the tool and append `tool.call` and `tool.result` or `tool.error`.
6. If a mutation occurred and a later step fails, restore the pre-run checkpoint after verifying its hash.
7. Append `run.finished` and return the run record with an evidence verification report.

Possible statuses are `completed`, `invalid_goal`, `blocked`, `approval_required`, `failed`, `rolled_back`, and `recovery_failed`.

## Evidence model

Each event contains a run ID, sequence number, timestamp, type, data, previous event hash, event ID, and event hash. The event hash is SHA-256 over canonical JSON of the event without `event_hash`. Verification checks sequence numbers, previous-hash links, and event hashes.

This provides tamper detection for local evidence. It is not a digital signature: an attacker who can rewrite the entire log and recompute hashes is outside the current trust boundary.

## Recovery model

A checkpoint contains a deep copy of memory and the SHA-256 hash of its canonical JSON. Restore requires the expected checkpoint ID and hash. If checkpoint data has been modified, restore fails closed and the run enters `recovery_failed` when automatic recovery was attempted.

Checkpoints are process-local. They are intended for local fault injection and recovery verification, not durable disaster recovery.

## Design boundaries

- No model inference or learned policy is hidden in the runtime.
- No shell, network, arbitrary file, or actuation tool is registered.
- Arithmetic is parsed and evaluated through a restricted AST evaluator, not Python `eval`.
- Memory keys and values have explicit validation and size limits.
- Persistent memory uses atomic replacement for local crash safety, but has no multi-process locking.

## Non-goals

APEX does not implement NOVA mobility behavior, DIAMOND physical convergence, external deployment, production identity, or commercial qualification. See `docs/CONVERGENCE.md` for shared-capability boundaries.
