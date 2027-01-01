# Installation, demonstration, and rollback

## Requirements

- Python 3.12 or a compatible Python 3 runtime with `sqlite3`
- No third-party packages
- No network access, paid API, GPU, or external service

## Install and verify

From the repository root:

```bash
python3 -m unittest discover -s tests -v
python3 tests/acceptance.py
python3 tests/measure.py
```

Initialize a local database:

```bash
python3 -m recoil --db recoil.db init
```

Run the synthetic workflow:

```bash
python3 -m recoil --db recoil.db demo --tenant acme --task demo-1 --amount-cents 1250
python3 -m recoil --db recoil.db status --tenant acme --task demo-1
python3 -m recoil --db recoil.db verify --tenant acme --task demo-1
```

Simulate an interruption and recover:

```bash
python3 -m recoil --db recoil.db demo --tenant acme --task demo-2 --crash-after 2
# expected exit code: 70
python3 -m recoil --db recoil.db plan --tenant acme --task demo-2 --mode resume
# copy plan_id from the JSON output
python3 -m recoil --db recoil.db apply --tenant acme --task demo-2 --plan PLAN_ID --approve
python3 -m recoil --db recoil.db status --tenant acme --task demo-2
```

Rollback after a crash:

```bash
python3 -m recoil --db recoil.db demo --tenant acme --task demo-3 --crash-after 3
# expected exit code: 70
python3 -m recoil --db recoil.db plan --tenant acme --task demo-3 --mode rollback
# copy plan_id from the JSON output
python3 -m recoil --db recoil.db apply --tenant acme --task demo-3 --plan PLAN_ID --approve
```

## Rollback of the software change

- To revert this change in Git, use the repository’s normal revert process for the pull request.
- To remove a local RECOIL database, delete the SQLite file and its `-wal`/`-shm` sidecars after closing all processes.
- To remove the local product files, delete the `recoil/`, `tests/`, `config/`, `contracts/`, `docs/`, `evidence/`, and release artifacts added by this change.
- No production system, external service, or customer data was modified.
