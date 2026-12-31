# Aerospace Standards and Framework Mapping

This document maps demonstrator capabilities to engineering themes. It is **not a compliance, certification, or flight-readiness statement**. Draft sources are identified explicitly.

| Framework / theme | Demonstrator mapping | Qualification still required |
|---|---|---|
| NASA FDIR Techniques DFE-7 | Fault detection, diagnosis, containment, recovery, and availability-oriented execution | Mission-specific FDIR analysis, independent verification, and operational validation |
| NASA-HDBK-1002 fault management lifecycle — reviewed draft | Fault injection, recovery evidence, configuration/provenance, and handoff process | Use an approved applicable baseline; perform lifecycle assurance and safety analysis |
| ECSS-E-ST-70-11C Rev.1 DIR1 space-segment operability — reviewed draft | Simulated operational modes, autonomy gates, communication loss, and degraded execution | Tailor requirements to a real mission and verify against the published standard |
| ECSS ground-segment and operations themes | Communication interruption and ground/authority escalation scenarios | Ground-segment interface and operational procedure verification |
| NIST AI Risk Management Framework themes | Explicit uncertainty, human escalation, provenance, and risk gates | Organizational AI governance, risk assessment, and independent evaluation |
| Aerospace software assurance themes | Deterministic tests, fault injection, traceable contracts, and reproducible release evidence | Software life-cycle processes, configuration control, V&V, and applicable certification evidence |

## Sources

- [NASA FDIR Techniques DFE-7](https://extapps.ksc.nasa.gov/reliability/Documents/Preferred_Practices/dfe7.pdf)
- [NASA-HDBK-1002 draft](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/636372main_NASA-HDBK-1002_Draft.pdf)
- [ECSS-E-ST-70-11C Rev.1 DIR1 draft](https://ecss.nl/wp-content/uploads/2024/07/ECSS-E-ST-70-11C-Rev.1-DIR1(5July2024).pdf)
- [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework)

## Qualification path for a future mission system

A future mission product would need mission-specific requirements, hazard and safety analyses, approved standards tailoring, independent design and code review, fault-tree/FDIR analysis, verification and validation, configuration management, secure key management, operational procedures, and formal release authorization. None of those activities is claimed complete here.
