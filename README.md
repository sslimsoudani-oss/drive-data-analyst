# drive-data-analyst
drive-data-analyst

## RECOIL black diamond invention

This branch adds **RECOIL 1.0.0**, a local recovery compiler for partially executed workflows, built for mission `PZ-ZAI-BLACK-DIAMOND-INVENTION-002`.

- Runnable source: `recoil/`
- Product specification: [docs/product-spec.md](docs/product-spec.md)
- Discovery and selection: [docs/discovery-and-selection.md](docs/discovery-and-selection.md)
- Commercial dossier: [docs/commercial-dossier.md](docs/commercial-dossier.md)
- Acceptance evidence: `evidence/acceptance-results.json`
- Baseline comparison: [evidence/baseline-comparison.md](evidence/baseline-comparison.md)
- Passive integration contracts: `contracts/`

Quick start:

```bash
python3 -m recoil --db recoil.db init
python3 -m recoil --db recoil.db demo --tenant acme --task demo-1
python3 -m recoil --db recoil.db verify --tenant acme --task demo-1
```

Run verification:

```bash
python3 -m unittest discover -s tests -v
python3 tests/acceptance.py
python3 tests/measure.py
```

Commercial status: **WTP_UNVERIFIED**. External competitive superiority: **UNVERIFIED**. The included adapter is synthetic and local.
