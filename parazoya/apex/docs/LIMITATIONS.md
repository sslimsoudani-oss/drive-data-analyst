# Known Limitations and Unresolved Risks

## Intelligence scope

- The planner is deterministic and restricted to the documented goal grammar.
- There is no language-model inference, learning, memory consolidation, or general reasoning.
- The runtime is not a general autonomous agent and must not be represented as one.

## Execution scope

- There is no network, shell, arbitrary file, or physical actuation tool.
- There is no real wall-clock execution timeout for tools; resource controls are structural limits rather than sandbox enforcement.
- The runtime is single-process and does not provide distributed orchestration.

## Evidence and recovery

- Evidence hashes are not digital signatures or trusted timestamps.
- Checkpoints are process-local and unencrypted.
- Persistent memory is JSON with atomic replacement but no multi-process locking.
- Recovery verifies local checkpoint integrity, not external backup durability.

## Interoperability

- The GENESIS-style adapter is a versioned integration interface, not verified live GENESIS compatibility.
- The included schema validator supports only the features used by APEX schemas; external systems should use a complete JSON Schema validator.
- Direct APEX/NOVA/DIAMOND code sharing is not assumed.

## Qualification and commercial status

- Tests and demonstrations are local evidence only.
- No production readiness, safety certification, security certification, or regulatory approval is claimed.
- Commercial readiness remains **WTP_UNVERIFIED**.

## Unresolved risks

- A compromised approver callback can authorize writes.
- A caller can disable rollback and thereby retain partial mutations after failure.
- Local file permissions remain the caller's responsibility.
- Performance measurements are environment-specific and are not capacity guarantees.
