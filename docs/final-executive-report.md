# Final executive report — PZ-ZAI-BLACK-DIAMOND-INVENTION-002

## 1. INVENTION NAME

**RECOIL 1.0.0 — Recovery via Intent-level Compensation and Ordered Replay**
Evidence label: **FAIT_VERIFIE** for the local implementation.

## 2. CUSTOMER PROBLEM

Multi-step agentic workflows can commit some side effects and then fail, causing duplicate payments, partial provisioning, or uncertain resume state.
Evidence label: **HYPOTHESE** for customer pain; no customer research was performed.

## 3. WHY IT IS DIFFERENT

RECOIL compiles a write-ahead intent/effect journal into reverse-ordered compensation for rollback or idempotent ordered replay for resume, binds the plan to a SHA-256 evidence chain, and requires explicit approval. It is not another orchestrator or generic agent.
Evidence label: **FAIT_VERIFIE** for the implemented mechanism; global uniqueness is **UNVERIFIED**.

## 4. WHAT WAS BUILT

- Python standard-library/SQLite runtime and CLI
- Tenant-scoped tasks, intents, effects, domain state, plans, and recovery records
- Rollback and resume planning with idempotency keys
- Hash-chained evidence, verification, and export
- Approval-gated recovery and blocked handling for non-compensatable effects
- Configuration, resource limits, interruption simulation, and recovery
- Regression tests, adversarial acceptance harness, manual baseline, and measurement harness
- Passive PARAZOYA/YOUAI/specialist/TITAN contracts
- Commercial dossier, handoffs, installation/rollback, license inventory, and known limitations

## 5. ACTUAL TEST RESULTS

- **7/7 regression tests passed**: `python3 -m unittest discover -s tests -v`
- **17/17 acceptance scenarios passed**: `python3 tests/acceptance.py`
- Covered: successful end-to-end, invalid input, missing initialized database, unauthorized action, prompt injection, tampered evidence, duplicate task, interrupted execution, restart recovery, cross-tenant access, resource limit, regression, blocked notification rollback, stale plan after tamper, duplicate recovery, config resource limit, and invalid plan.
- Raw commands, exit codes, and outputs: `evidence/raw/acceptance.log` and `evidence/acceptance-results.json`.
- Evidence label: **FAIT_VERIFIE**.

## 6. MEASURED ADVANTAGE

Baseline: manual SQL rollback runbook in `recoil/baseline.py`.

- Happy-path correctness: RECOIL 1, baseline 1.
- Interrupted rollback correctness: RECOIL 1, baseline 1.
- Duplicate recovery idempotency: RECOIL 1, baseline 0.
- Tamper detection: RECOIL 1, baseline 0 (baseline has no evidence chain).
- Valid evidence chain: RECOIL 1, baseline 0.
- Five fresh recovery runs each:
  - Mean elapsed: RECOIL 0.117732 s; baseline 0.100833 s; delta **+0.016899 s** for RECOIL.
  - Mean CPU: RECOIL 0.061778 s; baseline 0.063494 s; delta **-0.001716 s** for RECOIL.
  - Max peak RSS: RECOIL 20232 KiB; baseline 20128 KiB; delta **+104 KiB** for RECOIL.
- Human review effort: **NON_TESTE**.
- External competitive superiority: **UNVERIFIED**.

The measured advantage is functional recovery completeness and idempotency, not latency.

## 7. SECURITY & RESOURCES

- Tenant-scoped queries and default-deny behavior: **FAIT_VERIFIE** in local tests.
- Human approval gate: **FAIT_VERIFIE** in local tests.
- Tamper-evident evidence and stale-plan blocking: **FAIT_VERIFIE** in local tests.
- Resource limits for plan actions and input size: **FAIT_VERIFIE** in local tests.
- Runtime: Python standard library and SQLite; no paid API, GPU, network service, or customer data.
- Production authentication, authorization, and security acceptance: **NON_TESTE**.

## 8. COMMERCIAL HYPOTHESIS

ICP: B2B teams operating multi-step agent workflows. Buyer: AI operations or technology leader. Trigger: failed runs causing manual reconciliation or duplicate effects. Value hypothesis: safer, faster, more predictable recovery. Pricing, margin, distribution, retention, and ROI remain **HYPOTHESE**.
Commercial status: **WTP_UNVERIFIED**. No external outreach or fabricated customers/revenue/testimonials.

## 9. RELEASE & SHA-256

- Archive: `PZ-ZAI-BLACK-DIAMOND-INVENTION-002.zip`
- Archive contents include `SHA256SUMS` and `RELEASE_HASH.txt`; `RELEASE_HASH.txt` contains the SHA-256 of the release manifest.
- The ZIP’s own SHA-256 is delivered in `PZ-ZAI-BLACK-DIAMOND-INVENTION-002.zip.sha256` and the pull request report because a ZIP cannot contain its own final hash without changing itself.

## 10. LIMITATIONS

Synthetic local adapter only; no real external integrations; no production security acceptance; no external comparative benchmark; no customer ROI or WTP validation; tiny noisy benchmark; non-compensatable external effects require human runbook; database retention and distributed resource scheduling are not implemented.
Evidence labels: **NON_TESTE**, **DECLARE_NON_VERIFIE**, and **WTP_UNVERIFIED** as applicable.

## 11. NEXT ACTION

RICO technical review, KAYA product acceptance, and independent HiCo qualification. If approved, design a sandboxed customer pilot to validate recovery outcomes and WTP. No production deployment or external outreach is authorized by this release.
