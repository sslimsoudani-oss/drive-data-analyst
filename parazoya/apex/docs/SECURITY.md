# APEX Security and Safety Documentation

## Threat model

The primary threats are unauthorized mutation, unsafe tool behavior, malicious or malformed goals, evidence tampering, checkpoint corruption, and unsafe persistent-memory input. The runtime is intended for local single-user or isolated integration use.

## Controls

| Control | Implementation |
|---|---|
| Read-only default | Write tools are denied unless writes are explicitly enabled |
| Explicit write approval | Approver callback required for each enabled write |
| Fail-closed approval | Approver exceptions produce `approval_required` and no write |
| Tool allowlist | Only registered local tools can be invoked |
| Unknown-tool denial | Unregistered tools are rejected by policy and registry |
| Argument limits | Tool arguments limited to 16,384 bytes; policy limit configurable |
| Safe arithmetic | Restricted AST evaluator; no `eval`; depth, node, constant, exponent, and result limits |
| Memory validation | Key pattern and 65,536-byte JSON value limit |
| Atomic persistence | Temporary file, flush, fsync, and atomic replace for local memory writes |
| Evidence verification | Sequence, previous-hash, and event-hash checks |
| Checkpoint verification | SHA-256 integrity check before restore |
| No dangerous tools | No shell, network, arbitrary file, or actuation tool |

## Approval boundary

The approver callback is trusted local policy code. APEX does not implement external identity, human approval UI, or audit signing. A caller that enables writes must supply an approver appropriate to its threat model.

## Evidence limitations

The hash chain detects modification of an individual event or broken links when verification is performed. It does not provide digital signatures, trusted timestamps, secure storage, or protection against an attacker who rewrites the entire chain. Use external signed logging if those guarantees are required.

## Persistence limitations

The optional JSON memory file is not encrypted. It has no multi-process locking or role-based access control. Callers must protect the file with operating-system permissions and avoid shared concurrent writers.

## Recovery limitations

Checkpoints are process-local and unencrypted. They verify integrity but do not provide durable backup, secure erasure, or recovery after process loss.

## Safety statement

APEX has no physical actuation or mobility behavior. NOVA advisory-only and no-actuation constraints are not changed by this package. No production safety certification is claimed.
