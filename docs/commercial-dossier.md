# Gate 10 — commercial proof-to-value dossier

**Commercial status: WTP_UNVERIFIED.** No customers, revenue, ROI, testimonials, market adoption, or willingness to pay have been fabricated or validated.

## Positioning

- **ICP:** B2B teams running multi-step operational workflows with AI agents, especially finance operations, support operations, provisioning, and industrial maintenance.
- **Anti-ICP:** Teams with only single-step idempotent API calls, no partial-execution failures, or no need for cross-system recovery.
- **Buyer:** Head of AI Operations, CTO, or operations reliability leader.
- **Purchasing trigger:** A failed agent run causes duplicate side effects, manual reconciliation, or uncertain resume state.
- **Value proposition:** Compile an approved rollback/resume plan from the execution journal instead of reconstructing recovery manually.
- **Competitive alternatives:** Manual runbooks, backups, generic retries, Temporal-style durable workflows, provider idempotency, and cloud workflow error handling.
- **Pricing hypothesis:** Per-workflow or per-tenant recovery-plan usage; exact price is unvalidated.
- **Cost structure hypothesis:** Local runtime cost is near zero at demonstration scale; production cost would include adapters, hosting, support, security review, and integration engineering.
- **Gross-margin hypothesis:** Potentially attractive if adapter integration is reusable, but unmeasured.
- **Distribution channel hypothesis:** Developer/operations communities, technical pilots, and partnerships with agent platform teams.
- **Retention mechanism hypothesis:** Recovery plans become part of operational runbooks and repeat across workflows.
- **WTP validation experiment:** Conduct paid or committed-design-partner pilots with 3–5 teams; measure recovery time, duplicate-effect incidents, integration effort, and renewal intent. No outreach has been performed.

## One-page brief

**RECOIL** turns a partially executed workflow into a safe, approved recovery plan. It records write-ahead intents and effects, derives reverse-order compensation or ordered replay, and verifies a hash-chained evidence trail. The local demonstration uses a synthetic refund workflow and requires only Python and SQLite.

**Buyer outcome hypothesis:** Faster, more predictable recovery after interrupted agent runs with less manual reconciliation.
**Proof available:** 17 adversarial acceptance scenarios and 7 regression tests passed locally; raw logs and measurements are included.
**Proof not available:** Customer ROI, production readiness, external comparative superiority, and willingness to pay.

## Objection handling

- **“We already have retries.”** Retries address transient failures; RECOIL addresses partial completion and compensation across steps. Validate with a real interrupted workflow pilot.
- **“We already have a ledger.”** A ledger records history; RECOIL compiles actions and enforces recovery idempotency. Compare against the customer’s actual runbook.
- **“Can it undo emails or external payments?”** Not automatically. Non-compensatable effects produce a blocked plan requiring an external human runbook.
- **“Is it production secure?”** No production acceptance has been performed. The local CLI has tenant scoping and approval gates but is not a production identity system.
- **“Is it faster?”** In the tiny local recovery benchmark, RECOIL was slower by 0.016899 seconds on average. The measured advantage is functional completeness and idempotency, not latency.
- **“Will customers pay?”** Unknown; WTP_UNVERIFIED.

## Smallest credible pilot design

1. Select one synthetic or sandboxed multi-step workflow with reversible internal effects.
2. Inject a crash after step 2 or 3 in a test environment.
3. Run the customer’s current manual recovery runbook and RECOIL on equivalent fixtures.
4. Measure duplicate effects, recovery correctness, evidence completeness, elapsed time, and operator steps.
5. Require explicit human approval for every recovery plan.
6. Review results with the economic buyer before any pricing or production claim.

## Evidence pack contents

- `evidence/acceptance-results.json` and `evidence/raw/acceptance.log`
- `evidence/measurements.json`
- `evidence/baseline-comparison.md`
- `docs/competitive-intelligence.md`
- `docs/product-spec.md`
