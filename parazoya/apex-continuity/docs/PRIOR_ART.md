# Prior-Art Matrix and Differentiation Hypotheses

Research date: **2026-12-31**. This is a targeted technical review, not an exhaustive patent, legal novelty, or market study.

## Primary and technical sources

| Source | Relevance |
|---|---|
| [CCSDS 350.6-G-1 Space Missions Key Management Concept](https://ccsds.org/Pubs/350x6g1.pdf) | Key revocation, validity, trust anchors, and key-management lifecycle |
| [Princeton COS 418 Byzantine Fault Tolerance lecture](https://www.cs.princeton.edu/courses/archive/fall16/cos418/docs/L9-bft.pdf) | Byzantine failures, replication, quorums, and arbitrary node behavior |
| [Goldberg, Havelund, and McGann — Runtime Verification for Autonomous Spacecraft Software](https://havelund.com/Publications/rv-ieee-05.pdf) | Independent runtime oracles generated from expected behavior |
| [NASA FDIR Techniques DFE-7](https://extapps.ksc.nasa.gov/reliability/Documents/Preferred_Practices/dfe7.pdf) | Fault detection, isolation, recovery, and availability |
| [NASA-HDBK-1002 Fault Management Handbook — reviewed draft](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/636372main_NASA-HDBK-1002_Draft.pdf) | Lifecycle fault management; the reviewed copy is an unapproved draft |
| [ECSS-E-ST-70-11C Rev.1 DIR1 — reviewed draft](https://ecss.nl/wp-content/uploads/2024/07/ECSS-E-ST-70-11C-Rev.1-DIR1(5July2024).pdf) | Operability, autonomy, and fault-management themes; draft status preserved |
| [Engineering Trustworthy Agentic AI for Critical Systems](https://arxiv.org/html/2607.18548) | Verifiability, auditability, safety layers, and governance for agentic systems |
| [Assurance for Autonomy — JPL research overview](https://arxiv.org/pdf/2305.11902) | Spacecraft autonomy assurance and IV&V context; identified through search, full text retrieval was unavailable in this session |

## Candidate approach comparison

| Approach | Established basis | Challenge | Disposition |
|---|---|---|---|
| A. Distributed Mission Authority Continuity | BFT quorums, fencing epochs, key revocation | Quorum intersection alone does not prove recovery or evidence causality | Adopted with independent recovery proofs |
| B. Evidence-Driven Mission Recovery | Runtime verification, checkpointing, causal consistency | Partial observability and self-certification can invalidate recovery | Adopted with failure-visible proof obligations and quarantine |
| C. Adversarial Multi-Agent Assurance | Byzantine agents, false evidence, replay, correlated faults | A single oracle or shared state creates common-mode risk | Adopted as separate process verifiers with disagreement/common-mode tests |

## Selected mechanism

**Quorum-Verified Mission Continuity (QVCA)** combines monotonic authority epochs, independent process-isolated verifiers, matching decision quorums, recovery proof obligations, evidence quarantine, and append-only provenance.

### Genuinely original for this demonstrator

- The specific composition of independent process quorum, recovery proof obligations, authority epochs, evidence quarantine, and failure-visible recovery.
- The executable convergence chain from physical anomaly through independent controlled authority restoration.
- The explicit comparison of self-certified, single-oracle, and quorum recovery under identical attacks.

### Adaptations of established techniques

- HMAC authority envelopes and hash-chained evidence.
- BFT-style matching quorums and monotonic epochs.
- Runtime verification and checkpoint recovery.
- Fault injection and bounded model checking.

### Remains hypothesis

- IP relevance, patentability, market differentiation, production performance, and suitability for flight or mission-critical deployment.
- Resistance to arbitrary common-mode compromise and colluding verifiers.
- Live interoperability and aerospace qualification.

## Integration and qualification barriers

Independent key custody, asymmetric cryptography, hardware isolation where required, real-time constraints, mission-specific FDIR, formal V&V, standards tailoring, secure evidence storage, and live product adapter conformance remain future work.
