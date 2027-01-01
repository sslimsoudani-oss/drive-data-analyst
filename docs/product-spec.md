# RECOIL 1.0.0 — product identity and technical specification

## Identity

- **Name:** RECOIL
- **Full mechanism name:** Recovery via Intent-level Compensation and Ordered Replay
- **Version:** 1.0.0
- **Mission:** `PZ-ZAI-BLACK-DIAMOND-INVENTION-002`
- **Runtime:** Python 3.12 standard library and SQLite
- **License/dependency status:** Original mission source; no third-party runtime dependencies

## Gates 3 and 6 — capability and mechanism

1. **New capability:** Compile a partial workflow into an approved rollback plan or an idempotent resume plan.
2. **Mechanism:** Record an intent and idempotency key before each effect; persist effects and domain state in SQLite; derive reverse-ordered compensations or ordered replay actions; bind plans to a SHA-256 evidence chain; require explicit approval before applying.
3. **Limitation removed:** A failed multi-step execution no longer requires guessing which effects committed or manually reconstructing a recovery sequence.
4. **Why existing approaches are insufficient:** Retries and idempotency keys prevent some duplicates but do not automatically derive cross-step compensation or a safe resume plan. Orchestrators still require activity-specific idempotency and recovery design.
5. **PARAZOYA assets complemented:** Passive mission inputs/outputs, evidence references, tenant-scoped execution, approval gates, and resource budgets. No canonical self-registration or real TITAN dispatch is implemented.
6. **Local demonstration:** `python3 -m recoil demo`, `plan`, `apply`, `status`, `verify`, and `evidence` commands run against a synthetic refund workflow.
7. **Defensibility:** The combination of write-ahead intent records, deterministic plan compilation, idempotent recovery actions, and hash-chained evidence is the defensible mechanism. No global uniqueness claim is made.
8. **Falsification:** If interrupted workflows still produce duplicate effects, if tampered evidence is accepted, if cross-tenant access succeeds, or if recovery requires more effort than the manual comparator without a measurable benefit, the claimed value is falsified for the tested scope.

## Architecture

- `recoil/core.py`: schema, intent/effect journal, domain transitions, evidence chain, plan compiler, and recovery executor.
- `recoil/cli.py`: functional CLI, configuration, error mapping, and interruption simulation.
- `recoil/baseline.py`: manual SQL rollback comparator.
- `tests/`: regression, adversarial acceptance, and measurement harnesses.
- `contracts/`: passive integration contracts only.
- `evidence/`: raw commands, exit codes, outputs, acceptance results, and measurements.

### Data flow

1. `demo` creates a tenant-scoped task and domain state.
2. Each step writes an intent with a stable idempotency key before applying its effect.
3. Effect and domain-state changes commit in SQLite transactions.
4. Evidence records are appended with `prev_hash` and `hash`.
5. `plan` verifies evidence and compiles actions.
6. `apply --approve` verifies the plan head and executes idempotent recovery actions.

## CLI

```bash
python3 -m recoil --db recoil.db init
python3 -m recoil --db recoil.db demo --tenant acme --task demo-1
python3 -m recoil --db recoil.db status --tenant acme --task demo-1
python3 -m recoil --db recoil.db plan --tenant acme --task demo-1 --mode rollback
python3 -m recoil --db recoil.db apply --tenant acme --task demo-1 --plan PLAN_ID --approve
python3 -m recoil --db recoil.db verify --tenant acme --task demo-1
python3 -m recoil --db recoil.db evidence --tenant acme --task demo-1
```

Interruption simulation: `demo --crash-after 2` exits with code 70 after committing two steps. `demo --fail-after 2` records an interrupted task and exits 70.

## Configuration

See `config/recoil.example.json`:

- `database`: default SQLite path.
- `max_actions`: recovery plan action limit.
- `max_input_bytes`: task note size limit.
- `allowed_workflows`: default-deny workflow allowlist.

## Exit codes

| Code | Meaning |
|---:|---|
| 0 | Success |
| 2 | Invalid input or configuration |
| 3 | Duplicate task |
| 4 | Missing/uninitialized database or unsupported schema |
| 5 | Denied, unauthorized, or human review required |
| 6 | Tampered or stale evidence |
| 7 | Resource limit exceeded |
| 70 | Simulated interruption/crash |

## Security and recovery properties

- All task, plan, and evidence queries are tenant-scoped; missing or cross-tenant resources are denied.
- Plan application requires `--approve`.
- Recovery actions use stable idempotency keys and persistent recovery records.
- Evidence is hash-chained; modification is detected by `verify` and blocks planning/application.
- Non-compensatable external effects produce a blocked plan requiring an external human runbook.
- Input is stored and emitted as data; no shell, eval, or model instruction execution is performed.
- Resource limits cover plan actions and input size. Database size retention is not implemented.

## Known boundaries

The included adapter is synthetic and local. It does not integrate with real payment, notification, cloud, robotics, or industrial systems. SQLite tenant checks are not a substitute for production authentication or authorization.
