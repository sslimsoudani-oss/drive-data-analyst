# Baseline comparison

Baseline: manual SQL rollback runbook (`recoil/baseline.py`). All values below are local measurements, not customer evidence.

## Functional scenarios

| Scenario | RECOIL | Baseline |
|---|---:|---:|
| happy_path_correct | 1 | 1 |
| interrupted_rollback_correct | 1 | 1 |
| duplicate_recovery_idempotent | 1 | 0 |
| tamper_detected | 1 | 0 |
| evidence_chain_valid | 1 | 0 |

## Recovery measurements (5 fresh runs each)

| Metric | RECOIL | Baseline | Delta (RECOIL - baseline) |
|---|---:|---:|---:|
| Mean elapsed seconds | 0.117732 | 0.100833 | 0.016899 |
| Mean CPU seconds | 0.061778 | 0.063494 | -0.001716 |
| Max peak RSS KiB | 20232 | 20128 | 104 |

Human review effort: NON_TESTE. RECOIL exposes one explicit approval flag; cognitive effort is not observable.

Competitive superiority against external products: UNVERIFIED.
