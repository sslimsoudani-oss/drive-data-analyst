# Gate 4 — competitive intelligence

## Verified competitor facts

These facts come from official documentation opened during this session. They are documentation facts, not hands-on benchmark results.

1. **Temporal Activities** — [Temporal activity definition](https://docs.temporal.io/activity-definition) states that Temporal recommends idempotent Activities because Activities may execute more than once during retries. It also describes the case where an Activity succeeds but the worker crashes before notifying Temporal, causing a retry.
2. **Stripe idempotent requests** — [Stripe idempotent requests](https://docs.stripe.com/api/idempotent_requests) documents idempotency keys, saved responses for retries, parameter comparison, and API v1 key retention of at least 24 hours.
3. **AWS Step Functions error handling** — [AWS Step Functions error handling](https://docs.aws.amazon.com/step-functions/latest/dg/concepts-error-handling.html) documents default failure of an execution on state errors and configurable Catch/Retry behavior.
4. **Manual SQL rollback runbook** — the local comparator in `recoil/baseline.py` is an original synthetic baseline created for this mission; it is not a market product.

## Comparison

| Approach | Capability | Reliability | Security | Usability | Integration | Cost / resources | Limitations |
|---|---|---|---|---|---|---|---|
| Temporal Activities | Durable workflow execution and retries | Verified documentation: idempotency is required for safe retries | Vendor/platform controls; no independent security test here | SDK-based | Requires Temporal workers and infrastructure | Infrastructure and engineering effort; no benchmark measured | Does not by itself compile semantic compensation plans for arbitrary partial agent executions |
| Stripe idempotency | Provider-level duplicate-request suppression | Verified documentation: retries with the same key replay saved responses | Provider-controlled; key handling matters | API keys and SDKs | Provider-specific | Usage-based provider cost; no cost measurement here | Does not provide cross-system rollback or resume orchestration |
| AWS Step Functions | State-machine retry and catch workflows | Verified documentation: retry/catch support | AWS IAM and platform controls; not independently tested | Console and ASL definitions | AWS-specific | AWS service cost; no cost measurement here | Does not by itself provide generic compensation for external side effects |
| RECOIL local runtime | Compiled rollback/resume plans with evidence chain | Locally tested in this mission | Tenant-scoped CLI checks, approval gate, hash chain; not production authentication | Python CLI | Passive contracts only; no real adapter dispatch | Python standard library and SQLite; local measurements in `evidence/` | Synthetic adapter only; no production deployment or external benchmark |

## Evidence labels and gaps

- **VERIFIED COMPETITOR FACT:** The three documentation statements above.
- **VENDOR CLAIM:** Any broader capability claims made by vendors were not independently validated.
- **HYPOTHESIS:** RECOIL may reduce recovery effort for teams using multi-step agents; no customer validation was performed.
- **UNKNOWN:** Hands-on comparative benchmarks, production security, integration effort, and market adoption.
- **Competitive superiority:** **UNVERIFIED**. No external comparative benchmark was run.
