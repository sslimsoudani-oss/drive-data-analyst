# PARAZOYA APEX Intelligence Engine

Version: **1.0.0**  
Contract version: **1.0.0**  
Status: **locally qualified deterministic agentic runtime; not production certified**  
Commercial readiness: **WTP_UNVERIFIED**

APEX is a local-first, standard-library-only Python implementation of a policy-bound agentic loop. It plans deterministic steps, invokes safe tools, records hash-chained evidence, requires approval for writes when writes are enabled, and restores a verified checkpoint after a failed mutation sequence.

It does not perform model inference, network access, shell execution, arbitrary file tools, or physical actuation.

## Quick start

Requirements: Python 3.11 or newer. No third-party dependencies are required.

```bash
cd parazoya/apex
export PYTHONPATH=src
python -m apex version
python -m apex run "calculate 2 + 3 * 4"
python -m apex demo
```

Run the complete local qualification suite:

```bash
python scripts/qualify.py
```

The suite writes actual outputs to:

- `docs/TEST_OUTPUT.txt`
- `docs/DEMO_OUTPUT.json`
- `docs/PERFORMANCE.json`
- `docs/QUALIFICATION_REPORT.json`

## Goal language

Goals are UTF-8 strings with up to eight steps by default. Separate steps with `&&`.

| Goal | Tool | Default policy |
|---|---|---|
| `calculate 2 + 3 * 4` | bounded arithmetic evaluator | allowed |
| `hash apex` | SHA-256 | allowed |
| `echo hello` | text echo | allowed |
| `recall answer` | memory read | allowed |
| `remember answer=42` | memory write | denied unless writes and approval are enabled |

Examples:

```bash
PYTHONPATH=src python -m apex run "remember answer=42 && recall answer" --allow-writes --approve-writes
PYTHONPATH=src python -m apex run "remember answer=42 && calculate 1/0" --allow-writes --approve-writes
```

The second command demonstrates verified rollback: the write succeeds, the arithmetic step fails, and the pre-run memory snapshot is restored after its hash is verified.

## Safety defaults

- Read-only tools are allowed by default.
- Memory writes are denied unless `allow_writes=True`.
- When writes are enabled, an approver callback must explicitly approve each write.
- Approver exceptions fail closed.
- Unknown tools, oversized arguments, unsafe arithmetic, and invalid memory keys are rejected.
- No shell, network, or arbitrary file tool is registered.

See [docs/SECURITY.md](docs/SECURITY.md) for the complete threat model and residual risks.

## Package contents

- `src/apex/`: executable runtime, CLI, planner, policy engine, memory store, evidence log, recovery manager, benchmark, and adapter.
- `schemas/`: versioned JSON schemas for events, tool calls, tool results, memory records, and run manifests.
- `tests/`: deterministic unit and fault-injection tests.
- `examples/demo.py`: reproducible demonstration entry point.
- `scripts/qualify.py`: test, demo, and performance evidence generator.
- `scripts/build_package.py`: provenance, manifest, and ZIP generator.
- `docs/`: architecture, interfaces, security, scenarios, qualification, limitations, roadmap, convergence, and HICO handoff.
- `BUILD_PROVENANCE.json`: exact source commit and build environment after packaging.
- `MANIFEST.sha256`: SHA-256 hashes for package files.
- `dist/parazoya-apex-1.0.0.zip`: complete delivery archive.
- `dist/parazoya-apex-1.0.0.zip.sha256`: archive integrity hash.

## Rebuild the delivery archive

From a Git checkout of this repository:

```bash
cd parazoya/apex
python scripts/build_package.py
```

The build records the current Git commit in `BUILD_PROVENANCE.json`. The archive intentionally excludes `dist/` and Python cache files. `MANIFEST.sha256` excludes itself; verify it after extraction with:

```bash
sha256sum -c MANIFEST.sha256
```

## HICO handoff

See [docs/HICO_HANDOFF.md](docs/HICO_HANDOFF.md) for the integrity-check, isolated-copy, environment-check, reproduction, targeted-fix, and local-qualification procedure. APEX does not require HICO or a local GENESIS runtime to build or test.

## Known limitations

This is a deterministic reference runtime, not an autonomous general intelligence system. Checkpoints are process-local, the evidence chain is not a digital signature, persistent memory is single-process JSON, and no production, safety, or commercial certification is claimed. See [docs/LIMITATIONS.md](docs/LIMITATIONS.md).
