# APEX Mission Continuity Architecture

## Purpose

APEX Mission Continuity establishes, maintains, restricts, and recovers simulated mission authority using independently verifiable evidence under distributed failures, conflicting agents, compromised evidence, and interrupted execution. It is an offline engineering demonstrator, not flight software.

## Components

| Component | Responsibility |
|---|---|
| `runtime.ContinuityRuntime` | Mission execution, authority restriction, recovery, replanning, quarantine, human resumption, and reporting |
| `authority.AuthorityService` | HMAC-bound agent/action/resource/time/epoch authority envelopes |
| `ledger.EvidenceLedger` | Evidence freshness, integrity, contradiction, replay, causal-parent, uncertainty, and quarantine handling |
| `oracle.VerifierOracle` | Independent proof evaluation and verifier-local history |
| `verifier_service.py` | JSON-line protocol for separate OS-process verifier execution |
| `cluster.VerifierCluster` | Process lifecycle, decision collection, matching-quorum selection, and failure injection |
| `timeline.EventTimeline` | Append-only event history and authority-state trace |
| `invariants.py` | Eight machine-checkable invariants and bounded state-space exploration |
| `simulator.py` | Sixteen seeded adversarial mission campaigns |
| `convergence.py` | Full PARAZOYA convergence chain and failure-at-every-transition variants |
| `comparison.py` | Identical attack scripts against explicit reference models |
| `adapters.py` | Versioned APEX, NOVA, DIAMOND, AION SHIELD, and GENESIS-style mocks |

## Authority and recovery flow

```text
Mission action
  -> local evidence and authority checks
  -> fault or recovery request if required
  -> independent verifier processes
  -> matching 2-of-3 decision quorum
  -> verified recovery or continued restriction
  -> append-only event and authority trace
```

Normal actions use local evidence and authority checks. After a fault, revocation, epoch rotation, or explicit restriction, actions and recovery require independent continuity approval. Loss of quorum leaves authority restricted; it never silently restores the previous state.

## Independent verification boundary

Each verifier is launched with `subprocess.Popen` as a separate OS process. Each has its own verifier ID, HMAC key, oracle state, checkpoint history, and decision history. The mission process exchanges JSON messages over process pipes; it does not share a verifier object or mutable oracle state. Tests verify distinct process IDs and exercise unavailable, disagreeing, and corrupted verifiers.

A decision quorum requires at least two identical shared decision hashes. Per-verifier attestations remain distinct. If responses disagree or too many verifiers are unavailable, no matching quorum is formed and authority remains restricted.

## Recovery proof obligations

A recovery proof includes the last-good state and hash, full evidence chain and head, checkpoint ID and epoch, failure ID, causal parent, and an explicit `self_attested: false` marker. The independent oracle checks:

- evidence-chain and state hashes;
- evidence head and freshness;
- contradictory or false sensor evidence;
- current authority epoch and revoked agents;
- clock skew and out-of-order requests;
- visible original failure and checkpoint epoch;
- absence of self-certification.

Quarantine excludes selected records from current decisions while preserving them in the chain and provenance history.

## Assurance artifacts

The eight invariants are evaluated by executable tests, deterministic property sequences, and a bounded model checker. The checker explores transition sequences up to depth four by default and reports its assurance level explicitly: **bounded model checking, not a formal proof**.

## Non-goals

No real spacecraft control, operational access, actuation, hardware isolation, live cross-product integration, aerospace certification, or flight-readiness claim is included.
