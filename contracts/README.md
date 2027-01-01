# Passive integration contracts

These JSON files are interface contracts only. They do not register RECOIL as a canonical agent, dispatch TITAN missions, modify GENESIS, or implement a real external adapter.

Common contract requirements:

- Tenant-scoped data and explicit permissions; default deny.
- Declared capabilities and mission inputs/outputs.
- Acceptance criteria and evidence references.
- Failure handling and resource budgets.
- Approval-gated rollback with blocked handling for non-compensatable effects.
- No canonical self-registration or real TITAN dispatch.
