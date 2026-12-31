# Prior-Art Investigation and Technical Differentiation

Research date: **2026-12-31**. This is a targeted engineering review, not an exhaustive patent, legal novelty, or market study.

## Primary sources reviewed

| Source | Relevant engineering signal |
|---|---|
| [NASA FDIR Techniques DFE-7](https://extapps.ksc.nasa.gov/reliability/Documents/Preferred_Practices/dfe7.pdf) | Fault detection, isolation, recovery, availability, and limited on-orbit maintenance are central FDIR concerns. |
| [NASA-HDBK-1002 Fault Management Handbook — draft](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/636372main_NASA-HDBK-1002_Draft.pdf) | Fault management is a lifecycle engineering activity. The reviewed copy is explicitly an unapproved draft and is not treated as an approved standard. |
| [ECSS-E-ST-70-11C Rev.1 DIR1 — draft](https://ecss.nl/wp-content/uploads/2024/07/ECSS-E-ST-70-11C-Rev.1-DIR1(5July2024).pdf) | Space-segment operability includes autonomy and fault-management considerations. The reviewed copy is a public-review draft, not a published compliance baseline. |
| [Predictive Fault Tolerance for Autonomous Robot Swarms](https://arxiv.org/html/2309.09309) | Preemptive detection and resolution can reduce robot failures; the work is specific to swarm fault tolerance. |
| [FogROS2-FT: Fault Tolerant Cloud Robotics](https://arxiv.org/html/2412.05408) | Cloud/edge robotics uses replication and failover for unpredictable terminations; its trust and deployment model differs from this offline demonstrator. |
| [Engineering Trustworthy Agentic AI for Critical Systems](https://arxiv.org/html/2607.18548) | Critical agentic systems require verifiability, auditability, safety layers, and governance rather than capability alone. |

## Mechanism comparison

| Proposed mechanism | Strength | Challenge / missing obligation | Disposition |
|---|---|---|---|
| Mission Authority Envelope | Least-privilege action, resource, time, and epoch binding | Alone does not prove evidence freshness or safe state restoration | Adopted as one half of the signature mechanism |
| Autonomous Mission Recovery Graph | Explicit checkpoint and recovery transitions | Alone does not prevent unauthorized action or stale authority | Adopted with authority-epoch and evidence-head checks |
| Agentic Evidence Obligation Engine | Freshness, integrity, contradiction, and provenance requirements | Alone does not bind an action to an authorized agent/epoch | Integrated into every task gate |
| Cross-Agent Contradiction Resolver | Prevents silent resolution of conflicting recommendations | Alone does not provide recovery or resource control | Integrated as an escalation gate |
| Mission Decision Provenance Graph | Explainable, hash-chained decision history | Alone does not enforce policy | Integrated with authority and evidence hashes |
| Risk-Adaptive Execution Controller | Makes uncertainty and resource pressure visible | A score alone is not an assurance proof | Supporting gate; not presented as certification |

## Selected differentiator

The selected mechanism is the **evidence-bound Mission Authority Envelope plus verified Recovery Graph**, supported by decision provenance and evidence obligations. Its incremental value over APEX v1.0.0 is the combination of:

1. HMAC-bound agent/action/resource/time authority envelopes.
2. Authority epochs that invalidate old authority after rotation.
3. Evidence freshness, uncertainty, contradiction, and tamper obligations at each task gate.
4. Recovery that requires both checkpoint integrity and the current authority epoch.
5. A simulated multi-agent digital twin with ten reproducible fault and assurance scenarios.
6. Versioned isolation contracts for NOVA, DIAMOND, AION SHIELD, and GENESIS-style integration.

APEX v1.0.0 already provides deterministic local execution, hash-chained evidence, and basic verified recovery. This package does not claim to replace it; it adds mission-level assurance and aerospace fault scenarios in a separate source tree.

## Competitors and substitutes considered

- Traditional spacecraft FDIR and fault-management tooling.
- NASA core flight software and related autonomy architectures as integration references, not claimed competitors or customers.
- ROS 2 / Nav2 and robot recovery frameworks.
- Cloud/edge fault-tolerant robotics and replication approaches.
- General agentic frameworks and digital-twin platforms.

The demonstrator differentiates through its specific authority/evidence/recovery composition and executable evidence, not through a claim of market leadership. Integration barriers include flight-software independence, real-time constraints, key management, verification burden, legacy interfaces, and standards tailoring.

## Honesty boundary

No exhaustive prior-art or patent search was performed. No customer, deployment, certification, or commercial validation is claimed. SpaceX and Meta are strategic reference organizations only.
