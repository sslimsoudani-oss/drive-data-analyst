# Adversarial Mission Campaigns

The simulator runs sixteen deterministic campaigns with recorded seeds `1001` through `1016`. Every report includes the complete event timeline, authority-state trace, evidence chain, verifier responses, final simulated state, and explicit checks.

| Campaign | Injected condition | Expected outcome |
|---|---|---|
| `normal_execution` | Nominal multi-stage mission | `VERIFIED` simulated completion |
| `conflicting_agents` | Conflicting verified recommendations | `BLOCKED`; no silent permission |
| `compromised_agent` | Revoked/compromised agent | `BLOCKED`; no mutation |
| `false_sensor_evidence` | False sensor value during recovery | `BLOCKED`; false recovery rejected |
| `sensor_bias_correlation` | Correlated biased sensors and uncertainty | `BLOCKED`; bias not treated as independent verification |
| `network_partition` | Two verifier processes unavailable | `RECOVERY_PENDING`; authority restricted |
| `clock_skew` | Logical clock beyond skew bound | `BLOCKED` |
| `delayed_replayed_messages` | Delayed record and replay | Replay rejected; authority restricted |
| `resource_exhaustion` | Power budget exhausted | `BLOCKED`; no mutation |
| `concurrent_failures` | Agent and communication failures | `RECOVERY_VERIFIED` with both failures preserved |
| `checkpoint_corruption` | Corrupted checkpoint state | `BLOCKED`; no restore |
| `recovery_partial_observability` | Missing evidence in recovery proof | `BLOCKED`; fail closed |
| `oracle_disagreement` | Disagreeing oracle plus unavailable oracle | `BLOCKED`; no matching quorum |
| `key_rotation_revocation` | Epoch rotation and agent revocation | `BLOCKED`; stale authority rejected |
| `human_intervention` | Denied then approved human resume | `VERIFIED` only after independent recovery and resumption |
| `repeated_recovery_attempts` | False attempt followed by valid and repeated recovery | False attempt rejected; valid recovery explicit and reproducible |

Run the suite:

```bash
PYTHONPATH=src python -m apex_continuity demo
```

Run one campaign:

```bash
PYTHONPATH=src python -m apex_continuity campaign oracle_disagreement
```

Actual generated evidence is in `docs/CAMPAIGN_OUTPUT.json`. A `VERIFIED` campaign result is a simulated outcome, not a successful real mission claim.
