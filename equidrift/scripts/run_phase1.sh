#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=src
.venv/bin/python -m equidrift.cli prepare --config config/data.yaml
.venv/bin/python -m equidrift.cli audit --config config/data.yaml
.venv/bin/python -m pytest -q --junitxml=outputs/phase1/tests.xml
.venv/bin/python scripts/phase1_report.py
