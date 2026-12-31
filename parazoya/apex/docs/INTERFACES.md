# APEX Interfaces and Interoperability Contracts

Contract version: **1.0.0**  
Adapter version: **genesis.adapter.v1**

## Versioned schemas

| Schema | File |
|---|---|
| APEX event v1 | `schemas/event.v1.schema.json` |
| APEX tool call v1 | `schemas/tool-call.v1.schema.json` |
| APEX tool result v1 | `schemas/tool-result.v1.schema.json` |
| APEX memory record v1 | `schemas/memory-record.v1.schema.json` |
| APEX run manifest v1 | `schemas/run-manifest.v1.schema.json` |

The runtime includes a small validator for the JSON Schema features used by these files. It does not require the external `jsonschema` package. External consumers should validate against the published schemas with a standards-compliant validator.

## Goal interface

The CLI accepts a goal string and returns a JSON run record. The restricted grammar is documented in the README. A run record contains `run_id`, `goal`, `status`, `failure_reason`, `steps`, `memory`, `recovery`, `evidence`, and `contract_version`.

## Event interface

Events use the `apex.event.v1` contract. The adapter emits a CloudEvents-style envelope with:

- `specversion: 1.0`
- `type: parazoya.apex.event.v1`
- `source: parazoya/apex`
- event ID and timestamp
- a data payload containing the adapter version and original APEX event

Example adapter use:

```python
from apex.contracts import GenesisAdapter

adapter = GenesisAdapter()
envelope = adapter.to_envelope(event)
restored_event = adapter.from_envelope(envelope)
```

The adapter rejects unsupported envelope types, spec versions, and adapter versions. This is a versioned integration interface, not a claim of live GENESIS compatibility. No GENESIS runtime is required or contacted.

## Versioning policy

- Backward-compatible additions may use additive optional properties within a major contract version.
- Removing or changing required fields requires a new schema version.
- Adapters must declare their adapter version and reject unknown versions.
- Product teams may share schemas and adapter patterns, but must not assume direct code or baseline compatibility.

## Memory interface

Memory keys match `[A-Za-z0-9_.-]{1,128}`. Values must be JSON serializable and no larger than 65,536 bytes when canonically encoded. Persistent memory is a JSON object stored at a caller-selected local path.
