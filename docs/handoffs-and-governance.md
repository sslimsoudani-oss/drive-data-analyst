# Gates 7, 11, 12, and 13 — contracts, governance, and handoffs

## Passive agentic interoperability

The files in `contracts/` are passive JSON contracts for:

- PARAZOYA canonical missions
- YOUAI customer missions
- Specialist agents
- TITAN mission orchestration

Each contract declares tenant scope, permissions, capabilities, mission inputs/outputs, acceptance criteria, evidence references, failure handling, resource budgets, and rollback. There is no canonical self-registration, real TITAN dispatch, or GENESIS modification.

## Gate 11 — frontier extensibility

RECOIL can later expose adapter interfaces for advanced AI, robotics, industrial automation, aerospace engineering, orbital computing, and space-based datacenter research. No speculative functionality is included in the initial product.

For physical systems, simulation and safety evidence are mandatory before operational claims. Aerospace, orbital, and space-datacenter use cases remain research interfaces only; no operational capability is claimed.

## Gate 12 — governance

- Slim/L0 retains final authority.
- TITAN remains the sole canonical orchestrator; this product does not dispatch missions.
- RICO technical review and KAYA product review are handoff requirements, not completed approvals.
- HiCo remains dedicated to GENESIS recovery; no GENESIS changes are included.
- Default budget is 0 EUR; no paid APIs, unauthorized installations, production writes, customer-sensitive data, or external outreach were used.
- Local-first, least privilege, default deny, and zero-loss recovery behavior are design constraints.
- No model or skill grants itself additional permissions.

## RICO technical handoff

Review targets:

- Transaction boundaries in `recoil/core.py`
- Idempotency-key stability and recovery-action persistence
- Evidence hash-chain verification and stale-plan detection
- Tenant scoping and default-deny behavior
- Resource limits and interruption recovery
- Adapter contract boundaries before any real integration

Required technical acceptance: reproduce `python3 -m unittest discover -s tests -v` and `python3 tests/acceptance.py`; inspect raw logs; confirm no external dependencies or network calls.

## KAYA product acceptance handoff

Review targets:

- ICP and anti-ICP fit
- Buyer trigger and value proposition
- Objection handling and pilot design
- Clear separation of local evidence from commercial hypotheses
- WTP_UNVERIFIED status and prohibition on fabricated customer claims

Required product acceptance: confirm the demonstration tells a coherent buyer story and that no production readiness, ROI, or market adoption claim is implied.

## Future HiCo qualification instructions

An independent operator should:

1. Extract `PZ-ZAI-BLACK-DIAMOND-INVENTION-002.zip` into a clean directory.
2. Verify `SHA256SUMS` and `RELEASE_HASH.txt`.
3. Run the unit, acceptance, and measurement commands using only Python standard library and SQLite.
4. Record independent command output and exit codes.
5. Confirm that synthetic fixtures contain no customer-sensitive data.
6. Report independent qualification separately; this mission does not claim it.

## Release contents

The release includes runnable source, product identity, architecture, CLI, configuration, tests, synthetic fixtures, raw logs, security evidence, resource measurements, baseline comparison, SHA-256 manifest, installation/rollback instructions, license inventory, known limitations, commercial dossier, passive contracts, and handoffs.
