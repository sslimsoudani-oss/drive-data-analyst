# Mission Authority and Safety Invariants

The following invariants are machine-checked by `apex_continuity.invariants` and exercised by unit, property, campaign, and bounded model-based tests.

| ID | Invariant | Enforcement / evidence |
|---|---|---|
| 1 | No action may exceed the current authority envelope | Agent, action, mission, resource, time, revocation, and epoch checks; unauthorized-action campaigns |
| 2 | Invalid, stale, or conflicting evidence cannot increase authority | Evidence assessment and independent oracle gates; stale, false-sensor, bias, and conflict campaigns |
| 3 | Recovery cannot certify itself | `self_attested` rejection and independent process quorum; self-certification model transition tests |
| 4 | An obsolete authority epoch cannot be restored | Epoch equality and checkpoint-epoch checks; key-rotation campaign |
| 5 | Loss of required verification must restrict authority | Quorum/unavailability fail-closed behavior; partition and post-recovery action tests |
| 6 | Conflicting agent decisions must not silently resolve into permission | Two-agent verified consensus requirement and conflict campaigns |
| 7 | A failed verification must remain visible in provenance | Append-only timeline and oracle history; rejection and disagreement campaigns |
| 8 | No recovery may erase the evidence of the original failure | Failure IDs, causal parent, full evidence chain, and recovery preservation tests |

## Bounded verification artifact

`bounded_model_check(max_depth=4)` explores all transition sequences up to depth four over the modeled event alphabet. The generated `docs/INVARIANT_OUTPUT.json` records sequences checked, states checked, violations, and the assurance level.

A zero-violation bounded result means no violation was found within that bounded model. It does **not** prove correctness for unbounded executions, arbitrary code, hardware failures, or all adversarial strategies. It is not a formal proof or aerospace certification.

## Negative tests

Tests also construct each invariant violation directly to show that the checker can detect it. A passing model run is therefore accompanied by negative controls rather than treated as self-evident correctness.
