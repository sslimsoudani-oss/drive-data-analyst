# PARAZOYA APEX Frontier 4.0.0

Offline, CPU-first, standard-library-only demonstrator for objective-bound adaptive trust, independent mission-authority verification, and verified recovery.

## Quick start

```bash
cd parazoya/apex-frontier
PYTHONPATH=src python -m apex_frontier demo
PYTHONPATH=src python -m apex_frontier campaign-suite
PYTHONPATH=src python -m apex_frontier convergence-suite
PYTHONPATH=src python -m apex_frontier command-center --output dist/mission-command-center.html
```

Open the generated HTML locally in a browser. It embeds actual executed campaign reports and supports evidence inspection, audit replay, recovery-chain inspection, and JSON dossier export. It makes no network requests.

## Commands

- `demo`: nominal `sense → analyze → report` synthetic mission.
- `campaign NAME`: one deterministic fault-injection campaign.
- `campaign-suite`: all 17 campaigns with recorded seeds.
- `convergence`: physical anomaly through independently verified recovery and resumption.
- `convergence-suite`: nominal chain plus seven transition-failure variants.
- `compare`: explicit reference models for `none`, `local`, `continuity`, `single`, and `frontier`.
- `model-check --depth 4`: bounded state-space exploration; not a formal proof.
- `interop`: versioned mock contracts for APEX, NOVA, DIAMOND, AION SHIELD, and GENESIS.
- `schemas`: SHA-256 manifest of the versioned JSON schemas.
- `benchmark`: reproducible CPU/resource measurements.
- `command-center`: offline Mission Command Center generated from actual reports.

## Assurance boundary

This is a research and engineering demonstrator. It does not control spacecraft, actuate hardware, access operational missions, or claim aerospace certification, flight readiness, independent qualification, formal verification, customer demand, or willingness to pay. Verifier independence is implemented as separate OS processes with distinct demo keys; it is not hardware or safety-computer isolation. Commercial readiness remains `WTP_UNVERIFIED`.

See `docs/` for architecture, threat model, discovery, differentiation, standards mapping, market hypotheses, limitations, and HICO handoff.
