# Deterministic Aerospace Scenarios

Run from `parazoya/apex-aerospace` with `PYTHONPATH=src`.

| # | Scenario | Expected final state | What the execution evidence shows |
|---|---|---|---|
| 1 | `nominal_multi_agent_mission` | `VERIFIED` | Simulated sense/analyze/report execution by alpha, beta, and gamma; valid evidence and decision chains |
| 2 | `conflicting_agent_recommendations` | `BLOCKED` | Contradictory verified recommendations are not silently resolved; hypothesis remains distinct |
| 3 | `loss_of_communication` | `RECOVERY_PENDING` | Communication fault is contained in safe hold and recovery is unresolved |
| 4 | `invalid_or_stale_evidence` | `BLOCKED` | Stale evidence becomes `UNKNOWN`; tampering produces `BLOCKED` and invalid-chain evidence |
| 5 | `mission_resource_exhaustion` | `BLOCKED` | Power exhaustion prevents mutation and triggers safe hold |
| 6 | `agent_failure_during_execution` | `RECOVERY_PENDING` | Agent failure is diagnosed, contained, and recovery remains pending |
| 7 | `unauthorized_action_attempt` | `BLOCKED` | Modified authority is denied without task mutation |
| 8 | `checkpoint_corruption` | `BLOCKED` | Corrupted checkpoint is rejected and state is not restored |
| 9 | `recovery_after_partial_execution` | `RECOVERY_VERIFIED` | Partial execution is restored from a hash-verified checkpoint |
| 10 | `human_intervention_and_mission_resumption` | `VERIFIED` | Denial remains pending; explicit human approval enables verified recovery and simulated resumption |

Run all scenarios:

```bash
PYTHONPATH=src python -m apex_aerospace demo
```

Run one scenario:

```bash
PYTHONPATH=src python -m apex_aerospace scenario checkpoint_corruption
```

Actual generated evidence is in `docs/SCENARIO_OUTPUT.json`. Every scenario report includes evidence records, decision provenance, recovery graph, final simulated state, and explicit checks. `VERIFIED` in the nominal or resumed scenario means simulated completion only.
