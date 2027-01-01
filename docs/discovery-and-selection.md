# Gate 0–2: Discovery and Black Diamond selection

Mission: `PZ-ZAI-BLACK-DIAMOND-INVENTION-002`
Product selected: **RECOIL 1.0.0**

## Gate 0 — continuity and non-duplication

- The sandbox workspace was empty at mission start.
- The selected repository contained only `README.md` and one initial commit; no PARAZOYA source, artifacts, or L0 decision records were available.
- The result of `PZ-ZAI-SUPRA-DIAMOND-INVENTION-001` is unavailable: **PREVIOUS_INVENTION_UNKNOWN**.
- The names YOUAI, MAKIT, PROOFGATE, MISTRAL CONTINUOUS TRUST, OUTCOME LEDGER, SKILL INTELLIGENCE FACTORY, MERCATO, GENESIS, APEX, and NOVA are treated as non-duplication constraints. Their implementations and specializations were not available for inspection.
- RECOIL is designed as a recovery compiler, not as another orchestrator, outcome ledger, proof gate, or generic agent. Formal non-duplication review remains required because the comparison artifacts are unavailable.

## Gate 1 — three B2B opportunities

### A. Partial agentic workflow recovery — selected

- **Problem:** A multi-step agent can commit some side effects and then fail, leaving duplicate payments, partial provisioning, or uncertain resume state.
- **Target customer:** B2B teams operating support, finance, provisioning, or industrial workflows with agents.
- **Economic buyer:** Head of AI Operations, CTO, or operations leader.
- **Purchasing trigger:** A failed agent run causes manual reconciliation or duplicate side effects.
- **Current alternatives:** Manual runbooks, database backups, generic retries, workflow orchestrators, and provider-specific idempotency keys.
- **Unmet need:** A compiled, approved rollback/resume plan derived from write-ahead intents and current effects.
- **Unique mechanism:** Reverse-ordered compensation for rollback and idempotent ordered replay for resume, bound to a tamper-evident evidence chain.
- **Implementation feasibility:** High for a local SQLite demonstration; real adapter integrations remain out of scope.
- **Commercial hypothesis:** Teams will pay for reduced recovery effort and safer interruption handling.
- **Main risks:** Adapter-specific semantics, external side effects that cannot be undone, and integration effort.
- **Falsifiable experiment:** On synthetic interrupted workflows, compare manual rollback with RECOIL for duplicate effects, recovery correctness, evidence completeness, and recovery time.

### B. Sovereign model failover routing

- **Problem:** An enterprise agent depends on one model provider and has no governed local failover path.
- **Target customer:** Regulated enterprises with sovereign AI requirements.
- **Economic buyer:** CISO or head of AI platform.
- **Purchasing trigger:** Provider outage or policy restriction blocks production inference.
- **Current alternatives:** Multi-provider gateways, manual model selection, and provider failover features.
- **Unmet need:** Policy-aware failover with local evaluation and auditable routing decisions.
- **Unique mechanism:** A local policy compiler that maps workload constraints to approved model adapters.
- **Implementation feasibility:** Low for this mission because real provider adapters and evaluations require external services or credentials.
- **Commercial hypothesis:** Sovereign buyers may pay for governed failover.
- **Main risks:** Model quality, provider credentials, evaluation cost, and integration complexity.
- **Falsifiable experiment:** Route a fixed evaluation set across approved adapters and measure quality and latency; not executed in this mission.

### C. Industrial sensor anomaly triage

- **Problem:** Operators manually reconcile sensor anomalies with maintenance runbooks after downtime.
- **Target customer:** Industrial operations teams.
- **Economic buyer:** Plant manager or reliability leader.
- **Purchasing trigger:** Repeated downtime or manual anomaly investigation.
- **Current alternatives:** SCADA alarms, historians, spreadsheets, and manual triage.
- **Unmet need:** A recovery plan that correlates anomalies with safe maintenance actions.
- **Unique mechanism:** Simulation-backed action planning with safety evidence gates.
- **Implementation feasibility:** Low without sensor data, domain models, and safety validation.
- **Commercial hypothesis:** Reliability teams may pay for faster triage.
- **Main risks:** Safety, data quality, domain expertise, and hardware integration.
- **Falsifiable experiment:** Replay labeled sensor incidents and measure triage correctness; not executed in this mission.

## Gate 2 — weighted selection

Weights: customer pain 20%, technical differentiation 20%, commercial potential 20%, PARAZOYA synergy 15%, feasibility 10%, speed to proof 10%, resource efficiency 5%. Scores are 1–5 prioritization estimates, not validated customer evidence.

| Opportunity | Pain | Differentiation | Commercial | Synergy | Feasibility | Speed | Resource | Weighted score |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A. Partial workflow recovery | 5 | 3 | 5 | 5 | 5 | 5 | 5 | **4.60** |
| B. Sovereign model failover | 4 | 3 | 4 | 4 | 2 | 2 | 2 | **3.30** |
| C. Industrial sensor triage | 5 | 4 | 4 | 3 | 2 | 2 | 2 | **3.55** |

**Why A wins:** It has the highest feasible speed to proof, uses only local standard-library capabilities, and directly addresses a recurring operational failure mode.
**Why B is rejected:** Provider integrations and evaluations are not feasible under the 0 EUR local-first constraint.
**Why C is rejected:** Sensor data, domain models, and safety evidence are unavailable; a credible implementation cannot be demonstrated locally.
