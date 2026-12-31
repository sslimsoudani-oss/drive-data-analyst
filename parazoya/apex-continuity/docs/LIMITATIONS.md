# Known Limitations and Unresolved Risks

## Verification and independence

- Verifier processes are separate OS processes, not hardware-isolated safety computers.
- All verifiers share a host, OS, and source tree; common-mode failures and collusion remain possible.
- Demonstration HMAC keys are public, and mission authority verification requires a shared key assumption.
- Bounded model checking covers only the modeled transitions and depth; it is not a formal proof.
- Quorum availability can cause false negatives for valid recovery; the system fails closed instead of restoring authority.

## Mission simulation

- The digital twin is deterministic and small, not a high-fidelity spacecraft or physics model.
- Logical ticks are simulated time, not trusted clocks or real-time deadlines.
- There is no real spacecraft control, operational mission access, physical actuation, or external communication.
- No aerospace certification, flight readiness, or production readiness is claimed.

## Evidence and recovery

- Hash chains are not digital signatures or trusted timestamps.
- Checkpoints and evidence are process-local and unencrypted.
- Quarantine restricts selected records but does not provide secure deletion or external audit retention.
- Human authorization is a local boolean callback, not authenticated identity or approval workflow.

## Interoperability and market

- APEX, NOVA, DIAMOND, AION SHIELD, and GENESIS integrations are isolated mocks, not live conformance tests.
- Prior-art review is targeted, not an exhaustive patent or legal novelty search.
- Buyer, procurement, packaging, pricing, and partnership statements are hypotheses; commercial readiness remains **WTP_UNVERIFIED**.
