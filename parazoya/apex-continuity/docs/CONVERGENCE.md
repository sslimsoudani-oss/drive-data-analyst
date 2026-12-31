# PARAZOYA Convergence and Executable Chain

APEX Mission Continuity remains independent. TITAN remains the sole PARAZOYA orchestrator; this package creates no second global orchestrator.

## Executable chain

1. **Physical anomaly:** an isolated NOVA observation mock reports a degraded sensor state.
2. **Evidence conflict:** the new observation conflicts with prior evidence and produces a blocked assessment.
3. **Authority restriction:** the mission enters restricted authority and safe hold.
4. **Evidence quarantine and replanning:** the stale record is quarantined without erasing history; dependency-ready tasks are recomputed.
5. **Recovery request:** an injected agent failure creates a visible recovery obligation.
6. **Independent verification:** the process quorum evaluates the proof and either verifies or rejects recovery.
7. **Controlled authority restoration:** only after verified recovery do remaining tasks resume under continued quorum checks.

`run_convergence_suite` executes the nominal chain and seven variants with failure injected at each transition. Every variant is expected to stop or remain blocked; the nominal chain reaches simulated `VERIFIED` completion.

## Product boundaries

| Product | Integration representation |
|---|---|
| APEX | Planning, coordination, and replanning contracts |
| NOVA | Physical observations and fault-diagnosis mock |
| DIAMOND | Evidence obligations and recovery assurance mock |
| AION SHIELD | Security and trust decision mock |
| GENESIS | Versioned runtime event envelope mock |

These are isolated mocks and reproducible contracts. NOVA, DIAMOND, AION SHIELD, GENESIS, APEX v1.0.0, and APEX Aerospace baselines are not modified.

## Still hypothetical

Live cross-product runtime compatibility, shared physical actuation, merged product identities, direct source-tree compatibility, and commercial convergence without evidence.
