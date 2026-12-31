# Reproducible Demonstration Scenarios

Run from `parazoya/apex` with `PYTHONPATH=src`.

## 1. Read-only arithmetic

```bash
python -m apex run "calculate 2 + 3 * 4"
```

Expected: `status: completed`, result `14`, valid evidence chain.

## 2. Hash generation

```bash
python -m apex run "hash apex"
```

Expected: `status: completed`, SHA-256 digest with 64 hexadecimal characters.

## 3. Approved write and recall

```bash
python -m apex run "remember answer=42 && recall answer" --allow-writes --approve-writes
```

Expected: `status: completed`, memory contains `answer: "42"`, recall returns the same value.

## 4. Approval denied

```bash
python -m apex run "remember answer=42" --allow-writes
```

Expected: `status: approval_required`, memory remains empty, exit code `1`.

## 5. Default write denial

```bash
python -m apex run "remember answer=42"
```

Expected: `status: blocked`, memory remains empty, exit code `1`.

## 6. Verified rollback

```bash
python -m apex run "remember answer=42 && calculate 1/0" --allow-writes --approve-writes
```

Expected: `status: rolled_back`, memory returns to its pre-run state, recovery record has `verified: true`.

## 7. Full demonstration

```bash
python -m apex demo
```

Expected: `all_expected: true`. The actual generated output is in `docs/DEMO_OUTPUT.json`.

## 8. Fault injection

The unit suite injects approver exceptions, tool exceptions, evidence tampering, checkpoint corruption, missing checkpoints, and expected-hash mismatches. See `tests/test_fault_injection.py`, `tests/test_evidence.py`, and `tests/test_memory_recovery.py`.
