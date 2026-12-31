# Independent Verification Architecture

## Execution boundary

The verifier is not a second function in the mission process. `VerifierCluster` launches three independent Python OS processes using `subprocess.Popen`. Each process runs `apex_continuity.verifier_service` and communicates through JSON-line pipes.

Tests assert distinct process IDs and exercise real process startup, request/response, shutdown, termination, and unavailability behavior.

## Trust and key assumptions

- Each verifier has a distinct demonstration HMAC key and independent oracle state.
- Verifier decisions include per-verifier attestations and a shared decision hash for quorum comparison.
- The mission authority envelope uses a separate demonstration authority key.
- The mission process does not share mutable verifier state.

These are distinct software trust domains, not hardware roots of trust. The demonstration authority key must be shared with components that verify HMAC envelopes; this is a residual common-mode assumption. Production deployment would require asymmetric signatures or a reviewed key-management architecture, hardware-backed keys where appropriate, and independent key custodians.

## Quorum rule

A continuity decision is allowed only when at least two verifiers return the same shared decision hash with `allowed: true`. Per-verifier IDs and attestations do not collapse into a shared identity. Disagreement, invalid proofs, or insufficient matching responses produce no quorum and fail closed.

## Failure behavior

| Condition | Required behavior | Demonstrated by |
|---|---|---|
| Invalid or false recovery proof | Deny and preserve failure history | False-recovery, checkpoint-corruption, partial-observability campaigns |
| Verifier unavailable | Restrict authority; recovery pending if quorum cannot be evaluated | Network-partition and post-recovery tests |
| Oracle disagreement | No matching quorum; no silent permission | Oracle-disagreement campaign |
| Corrupted verifier state | Detect disagreement and prevent unsupported quorum | Common-mode state-corruption test |
| Epoch rotation/revocation | Reject obsolete authority and revoked agents | Key-rotation campaign |
| Verifier process failure during post-recovery action | Block the action | Post-recovery quorum test |

## Common-mode limitations

All verifier processes run on the same host, operating system, and source tree. A common OS compromise, shared source defect, or shared trust-anchor compromise can affect multiple processes. The package tests selected common-mode faults but does not claim hardware isolation, safety-computer independence, Byzantine quorum correctness under arbitrary collusion, or protection against every common-mode failure.
