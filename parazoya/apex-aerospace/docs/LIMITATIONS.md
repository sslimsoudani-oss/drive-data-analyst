# Known Limitations and Unresolved Risks

## Mission and twin scope

- The digital twin is a small deterministic simulation, not a high-fidelity spacecraft or physics model.
- The planner supports the included task graph, not general mission reasoning or learned autonomy.
- There is no real spacecraft control, operational mission access, physical actuation, or external communication.
- No flight readiness, aerospace certification, or production readiness is claimed.

## Assurance and security scope

- Logical ticks are simulation time, not trusted wall-clock or mission time.
- The demonstration HMAC key is public test material; production key management is absent.
- Evidence and decision hashes are not digital signatures or trusted timestamps.
- Checkpoints are process-local, unencrypted, and not durable disaster recovery.
- Human authorization is a local boolean callback, not an authenticated approval system.
- There is no real execution timeout, sandbox, multi-process locking, or distributed consensus.

## Interoperability scope

- NOVA, DIAMOND, AION SHIELD, and GENESIS integrations are isolated mocks and versioned contracts only.
- No live endpoint conformance or cross-product runtime compatibility is claimed.
- APEX, NOVA, and DIAMOND source trees and commercial paths remain independent.

## Evidence and commercial scope

- Tests and scenarios are local demonstrator evidence, not operational or certification evidence.
- Performance measurements are environment-specific and not capacity guarantees.
- Prior-art review is targeted, not an exhaustive patent or legal novelty search.
- Market, buyer, packaging, and pricing statements are hypotheses; commercial readiness remains **WTP_UNVERIFIED**.
