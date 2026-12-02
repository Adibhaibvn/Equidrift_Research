**EquiDrift research implementation**

Phase 1 is implemented from scratch: verified public data, streaming XES ingestion, event/case tables, fixed-horizon outcomes, manuscript audit and scientific tests. See [the Phase 1 report](docs/phase1_summary.md), [protocol](docs/protocol.md), and [endpoint decision](docs/endpoint_decision.md). Paths and commands below are relative to this project directory.

The existing `.venv` is ready to use. To reproduce in a new environment with Python 3.12:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock.txt
```

Raw files are local research inputs, excluded from normal Git history. If needed, retrieve the XES from the official URL declared in `config/data.yaml` and verify its pinned checksums. Preserve `4tu_record.html`, `4tu_metadata.json` and DATA.xml for provenance. Read the source terms before redistributing data. Original documents are optional for regeneration of the numerical audit; their frozen claims are encoded explicitly in the audit module.

Run the complete Phase 1 computation:

```bash
bash scripts/run_phase1.sh
```

Or run its steps individually:

```bash
PYTHONPATH=src .venv/bin/python -m equidrift.cli prepare --config config/data.yaml
PYTHONPATH=src .venv/bin/python -m equidrift.cli audit --config config/data.yaml
.venv/bin/python -m pytest -q
PYTHONPATH=src .venv/bin/python scripts/phase1_report.py
```

Outputs: compressed Parquet under `data/processed/`; CSV/JSON audit artifacts under `outputs/phase1/`; readable report and data dictionary under `docs/`. The full ingestion preserves the original case/event ordering, timestamps, lifecycles, offer identifiers and all flat event attributes as JSON. It does not collapse workflow lifecycle events into cases or remove repeated activities.

The CSVs here are machine-readable analysis artifacts and can also be opened in a spreadsheet editor. Rates are proportions unless a column explicitly says percent or pp. Do not substitute `accepted_any` for `outcome` without naming the changed estimand. `feature_available_at` is deliberately null because trace-level attributes have no independent timestamps.

Use `docs/protocol.md` for the committed research boundaries and future evaluation design. Do not describe later experiments as completed until their outputs exist. Dependency versions and source/configuration hashes are recorded in the run/release manifests. No license granting public rights in authors' code or third-party data is invented by this repository.
