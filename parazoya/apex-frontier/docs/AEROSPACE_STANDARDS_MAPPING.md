# Aerospace standards and engineering-practice mapping

This document maps engineering concerns to implementation evidence. It is **not** a compliance matrix, certification claim, or flight-readiness assessment.

| Practice or reference | Relevant concern | Frontier evidence | Limitation |
|---|---|---|---|
| NASA FDIR preferred practices | Detect, isolate, and recover from faults | Fault containment, safe hold, checkpoint recovery, independent approval, preserved failure history | Synthetic FDIR only; no operational FDIR qualification. |
| NASA-HDBK-1002 Draft 2 | Fault management and software assurance | Threat model, invariant tests, adversarial campaigns, independent process boundary | Source is explicitly draft; no compliance claim. |
| ECSS-E-ST-70-11C Rev.1 | Space-segment operability | Versioned mission contracts, synthetic operability scenarios, audit evidence | No ECSS requirements analysis or certification. |
| CCSDS 350.6-G-1 | Space-mission key management concept | Epoch rotation, revocation, demo HMAC keys | No secure key management, key ceremony, or CCSDS compliance. |
| Runtime verification for autonomous spacecraft | Monitor autonomy software at runtime | Ten invariant predicates, authority trace, bounded model checking | Bounded abstract model, not formal verification. |
| SpaceOps digital-twin practices | Real-time operations twins | Offline synthetic mission state and campaign reports | No high-fidelity physics, operational data, or real-time connection. |
| Onboard mission replanning research | Adaptive cooperative replanning | Dependency graph and post-recovery replanning | No learned planner or cooperative optimization claim. |

## Qualification roadmap

A future qualification program would need applicable requirements tailoring, independent IV&V, verified requirements traceability, rigorous configuration management, operational safety analysis, secure key management, high-fidelity simulation, and evidence review by the responsible authority. None of those activities is claimed here.
