# Enterprise demonstration guide

## Offline setup

Requirements: Python 3.10 or newer; no third-party packages; no network access.

```bash
cd parazoya/apex-frontier
export PYTHONPATH=src
python -m apex_frontier demo
python -m apex_frontier command-center --output dist/mission-command-center.html
```

Open `dist/mission-command-center.html` in a local browser. The generated file embeds its data and makes no external requests.

## Demonstration path

1. **Overview**: inspect synthetic power, data, thermal, communication, agent health, completed tasks, authority epoch, trust dimensions, and verifier availability.
2. **Fault campaigns**: select any of the 17 executed campaigns. The matrix shows expected and actual outcomes and the actual check object.
3. **Evidence provenance**: select a record to inspect its payload, causal parent, record hash, and previous hash. Quarantine and failure records remain visible.
4. **Audit & replay**: inspect the hash-chained event timeline and authority-state trace; use Replay audit to step through the actual events.
5. **Recovery workflow**: inspect the nominal NOVA → DIAMOND → APEX → independent verification → controlled restoration chain and the seven injected transition failures.
6. **Evidence dossier**: select a campaign and export JSON containing the actual report, report hash, contract manifest, version, and assurance boundary.

## Suggested enterprise scenarios

- Show a nominal mission with three verified tasks.
- Show conflicting agent recommendations producing no silent permission.
- Show false recovery rejection while the original failure remains visible.
- Show verifier partition leaving recovery `RECOVERY_PENDING`.
- Show the objective gate blocking a science-threshold violation in `frontier` mode and the reference behavior in other modes.
- Show extraction of the release ZIP and independent manifest/test verification.

## Evidence dossier contents

The Python `evidence_dossier` function and browser export include:

- Dossier schema and product version.
- Architecture and interoperability contract identifiers.
- Simulated-data declaration.
- Selected report and reproducibility hash.
- Versioned schema manifest.
- Explicit assurance boundary.

The dossier is evidence for evaluation, not a certification artifact.
