# drive-data-analyst

Local-first deterministic CSV analysis with persistent analytical sessions.

## Source recovery

`SOURCE_UNAVAILABLE`: the previous MVP source was not present in the current workspace, and the preserved GitHub repository contained only the initial README commit on `main`, with no other branches, tags, or pull requests. This implementation therefore adds only the missing local-first capability. It does not claim to recover the reported 49-test MVP.

## Capabilities

- Fixed CSV tools: load, count, describe columns, filter rows, and aggregate by group.
- Read-only Drive connector contract with synthetic local backend for tests.
- Persistent JSON session metadata and content-addressed CSV storage.
- SHA-256 dataset version tracking and changed-dataset detection through `refresh`.
- Stale-result marking when the active dataset changes or stored content is tampered with.
- Evidence attached to every numerical answer.
- Deterministic follow-up aggregation and session recovery.
- CSV only, maximum 5 MB and 100000 data rows.
- No arbitrary code execution, no Drive writes, and no real sensitive data in tests.

The conversational parser intentionally supports a fixed grammar. Unsupported requests return an error instead of inventing an answer.

## Supported questions

- `how many rows are there?`
- `describe columns`
- `describe column amount`
- `filter rows where region = east`
- `show rows where amount >= 20`
- `sum amount by region`
- `average amount by region`
- `min amount by region` / `max amount by region`
- `count rows by region`
- `and by category` after an aggregate question

## Local execution

Clone the repository and run commands from its root. Python 3.12 or newer is required; there are no runtime dependencies.

```bash
gh repo clone sslimsoudani-oss/drive-data-analyst
cd drive-data-analyst

PYTHONPATH=. python -m unittest discover -s tests -t . -v

STATE_DIR=/tmp/drive-data-analyst-state
SESSION_ID=$(PYTHONPATH=. python -m drive_data_analyst --state-dir "$STATE_DIR" create)
PYTHONPATH=. python -m drive_data_analyst --state-dir "$STATE_DIR" load \
  --session-id "$SESSION_ID" --source tests/fixtures/sales.csv
PYTHONPATH=. python -m drive_data_analyst --state-dir "$STATE_DIR" ask \
  --session-id "$SESSION_ID" "sum amount by region"
PYTHONPATH=. python -m drive_data_analyst --state-dir "$STATE_DIR" ask \
  --session-id "$SESSION_ID" "and by category"
PYTHONPATH=. python -m drive_data_analyst --state-dir "$STATE_DIR" show \
  --session-id "$SESSION_ID"
```

Use `refresh --session-id "$SESSION_ID"` after changing the source file to detect a new SHA-256 and mark earlier results stale. A Drive URL requires a `ReadOnlyDriveConnector`; the CLI's local-first path intentionally accepts local CSV files only.

## Verification artifacts

- `tests/fixtures/`: synthetic CSV fixtures only.
- `artifacts/test-results.txt`: raw unittest output.
- `artifacts/verification.json`: test command, status, and test count.
- `artifacts/source-recovery.txt`: source-recovery evidence.
- `SHA256SUMS`: SHA-256 manifest for the delivered source, tests, fixtures, documentation, and artifacts.

Regenerate and verify the manifest with:

```bash
python scripts/generate_manifest.py
sha256sum -c SHA256SUMS
```

## Delivery status

The work is on local branch `vibe/local-first-37ff64`. No push, merge, Mistral Cloud deployment, or pay-as-you-go activation was performed. GitHub delivery requires separate L0 authorization.

See [docs/FUTURE_MISTRAL_DEPLOYMENT.md](docs/FUTURE_MISTRAL_DEPLOYMENT.md) for the optional future deployment contract.
