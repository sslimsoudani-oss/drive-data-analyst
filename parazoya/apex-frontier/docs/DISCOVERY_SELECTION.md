# WILD discovery and selection report

Mission: `PZ-APEX-AEROSPACE-SUPRA-FRONTIER-001`  
Product version: 4.0.0  
Method: MODE B defined-product engineering; no restart of an already defined product discovery funnel.

## Labels used below

- **Established technology**: documented prior art or an established engineering practice.
- **Research hypothesis**: plausible but not validated by this demonstrator.
- **Original PARAZOYA contribution**: the specific composition or executable obligation binding implemented here.
- **Unverified differentiation**: requires external evaluation; not claimed as proven novelty.
- **Technical limitation**: a bound or missing capability visible in this package.

## 15 technological or market anomalies

1. Task-success optimization can preserve an agent action while violating the mission objective.
2. Provenance is often recorded after a decision instead of being an execution obligation.
3. Recovery implementations can certify their own restored state.
4. Quorum availability is frequently confused with quorum correctness.
5. Stale evidence and clock skew can silently reuse an obsolete observation.
6. Correlated sensors can create common-mode false confidence.
7. Digital twins often visualize telemetry without binding it to authority transitions.
8. Human authorization is not always bound to a specific authority epoch and recovery proof.
9. Cross-product integrations lack versioned semantics and failure behavior.
10. Verifier unavailability must restrict authority rather than become an implicit grant.
11. Resource exhaustion can invalidate science or safety objectives even when a task completes.
12. Audit replay requires tamper-evident event ordering, not only a log file.
13. Standards mapping is frequently mistaken for compliance or certification.
14. Buyers need inspectable evidence dossiers rather than a count of agent features.
15. Offline reproducibility is valuable, but it does not establish production or flight qualification.

## 40 divergent technical opportunities

1. Authority epochs with monotonic revocation.
2. Obsolete-epoch recovery rejection.
3. Quorum agreement over shared decision hashes.
4. Separate OS-process verifier execution.
5. Per-verifier HMAC attestations.
6. Evidence TTL and future-observation rejection.
7. Contradiction detection across fresh verified records.
8. Quarantine without erasing provenance history.
9. Causal recovery dependency obligations.
10. Checkpoint state and evidence-head hashes.
11. Self-certified recovery rejection.
12. Epoch-bound recovery proofs.
13. Minimum-of-dimensions adaptive trust ceilings.
14. Mission-phase authority ceilings.
15. Recovery-status authority ceilings.
16. Machine-checkable mission-objective predicates.
17. Dependency-aware replanning after verified recovery.
18. Human authorization bound to recovery and resumption.
19. Reproducible synthetic mission digital twin.
20. Seeded adversarial campaign execution.
21. Hash-chained decision timeline.
22. Authority-state trace for every event.
23. Bounded state-space model checking.
24. Deterministic unit and integration tests.
25. Oracle disagreement and common-mode fault injection.
26. Clock-skew and out-of-order evidence tests.
27. Replay and causal-parent detection.
28. Resource-exhaustion fault injection.
29. Key rotation and agent revocation scenarios.
30. Isolated cross-product interoperability mocks.
31. Versioned JSON schemas and contract validation.
32. Offline Mission Command Center.
33. Exportable enterprise evidence dossier.
34. Reproducible CPU and traced-memory benchmarks.
35. SHA-256 source manifest.
36. Isolated ZIP extraction and release verification.
37. Explicit reference-model comparison.
38. Aerospace standards mapping without compliance claims.
39. Market segmentation without invented demand.
40. HICO integrity, isolation, reproduction, and qualification handoff.

## Eight candidates challenged

| Candidate | Technical idea | Challenge and disposition |
|---|---|---|
| A. Objective-bound adaptive trust | Authority is capped by evidence, agent integrity, verifier confidence, mission phase, environment, and recovery ceilings; objective predicates are checked during execution, replanning, and recovery. | Strongest executable composition. Selected, with explicit prior-art caveat. |
| B. Distributed authority continuity | Epochs, revocation, and a 2-of-3 OS-process quorum prevent stale authority resurrection. | Valuable and implemented, but insufficient alone for objective preservation. Finalist. |
| C. Evidence-driven recovery graph | Recovery requires causal failure, checkpoint, evidence, and independent proof obligations. | Valuable and implemented, but insufficient alone for adaptive execution gating. Finalist. |
| D. Adversarial multi-agent assurance | Conflict, Byzantine, replay, and common-mode campaigns test agent and verifier behavior. | Necessary qualification method, not a complete authority mechanism by itself. |
| E. Mission digital twin only | Synthetic states, resources, partitions, and failures provide repeatable evidence. | Useful test environment, not an authority control by itself. |
| F. Fully formal verified planner | A complete formal planner and proof would be ambitious. | Not established here; bounded model checking is not represented as a formal proof. Rejected for this release. |
| G. Hardware-rooted trust | A hardware root could strengthen key isolation. | Not implemented; no hardware-isolation claim is made. Deferred. |
| H. Generic agentic framework | More agents and modules without authority obligations. | Rejected because it does not address the critical invariant set. |

## Three finalists and selection

1. **A — objective-bound adaptive trust**: selected because it binds trust adaptation and objective preservation to actual execution and recovery decisions.
2. **B — distributed authority continuity**: retained as the independent-process quorum substrate.
3. **C — evidence-driven recovery graph**: retained as the proof-obligation and causal-history substrate.

The selected mechanism is a **composition of established techniques with a specific PARAZOYA objective-binding layer**, not a claim that adaptive trust, Byzantine quorums, provenance, or recovery graphs were invented from nothing. The close prior art in mission-provenance trust makes broad novelty claims unverified.

## Primary sources reviewed

| Source | Date | Relevance and limitation |
|---|---|---|
| [Malkhi and Reiter, Byzantine quorum systems](https://reitermk.github.io/papers/1998/DC.pdf) | 1998, *Distributed Computing* 11:203–213 | Established quorum foundation; does not prove this application's safety. |
| [Goldberg, Havelund, and McGann, Runtime Verification for Autonomous Spacecraft Software](https://havelund.com/Publications/rv-ieee-05.pdf) | 2005 IEEE Aerospace Conference | Established runtime-monitoring approach; this package uses executable state checks, not a claimed formal monitor proof. |
| [CCSDS 350.6-G-1, Space Missions Key Management Concept](https://ccsds.org/Pubs/350x6g1.pdf) | November 2011 | Informs key-lifecycle concerns; demo keys are not a CCSDS-compliant key-management implementation. |
| [NASA-HDBK-1002 Draft 2](https://www.nasa.gov/wp-content/uploads/2015/04/636372main_NASA-HDBK-1002_Draft.pdf) | 2 April 2012; explicitly draft | Fault-management and assurance context; not an approved compliance basis. |
| [NASA FDIR Technique DFE-7](https://extapps.ksc.nasa.gov/reliability/Documents/Preferred_Practices/dfe7.pdf) | Publication date not asserted from search metadata | Fault detection, isolation, and recovery practice context. |
| [ECSS-E-ST-70-11C Rev.1, Space segment operability](https://ecss.nl/standard/ecss-e-st-70-11c-rev-1-space-segment-operability-15-october-2025/) | 15 October 2025 | Operability context only; no ECSS compliance claim. |
| [SpaceOps 2025 ID #184, Space Teams: Digital Twins for Real-Time Operations](https://publications.spaceops.org/2025/0184) | Montreal, 26–30 May 2025 | Digital-twin operations context; the demonstrator is synthetic and offline. |
| [Kwan et al., Onboard Mission Replanning for Adaptive Cooperative Multi-Robot Systems](https://arxiv.org/abs/2506.06094) | arXiv v4, 13 November 2025 | Replanning prior art; this package implements a deterministic dependency graph, not the paper's learned planner. |
| [ProvTrust-UAV, Counterfactual Mission Provenance Intelligence](https://www.mdpi.com/2079-9292/15/16/3670) | 17 August 2026; DOI `10.3390/electronics15163670` | Close adaptive-trust/provenance prior art; differentiation remains unverified pending external comparison. |

## Selection evidence

The executable reference comparison in `evidence/qualification/comparison.json` shows that the `frontier` mode rejects unauthorized action, false evidence, false recovery, and the tested objective violation, while valid recovery is `RECOVERY_VERIFIED` with independent OS-process verification. These are results for the explicit reference models in this package, not measurements of historical APEX binaries or a market claim.
