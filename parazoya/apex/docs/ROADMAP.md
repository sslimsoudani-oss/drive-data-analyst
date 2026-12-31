# Enhancement and Future Evolution Roadmap

## Verified in version 1.0.0

- Deterministic local agent loop.
- Read-only defaults and approval-gated writes.
- Safe local tools and bounded arithmetic.
- Hash-chained evidence and verified recovery.
- Versioned schemas and adapter pattern.
- Reproducible tests, fault injection, demonstrations, and performance output.

## Next engineering candidates

1. Add durable, encrypted checkpoint storage with explicit retention and deletion controls.
2. Add signed evidence export with caller-supplied keys and external timestamping.
3. Add multi-process memory locking or a small local transactional store.
4. Add execution deadlines and resource isolation for third-party tools.
5. Add a model-backed planner behind the same policy and evidence interfaces, with deterministic fallback tests.
6. Add conformance tests for a real GENESIS-compatible endpoint when such an endpoint is authorized.
7. Add cross-product adapter conformance fixtures for APEX, NOVA, and DIAMOND without merging their source trees.

## Hypothetical or unauthorized

- External deployment or public exposure.
- Paid dependencies or paid services.
- Physical actuation or mobility control.
- Production certification claims.
- Commercial validation while evidence remains **WTP_UNVERIFIED**.

Each candidate requires fresh qualification evidence before its status is changed.
