#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=src
mkdir -p outputs/phase4
.venv/bin/python -m pytest -q --junitxml=outputs/phase4/tests.xml
if [ ! -f outputs/phase4/pilot.json ]; then
  .venv/bin/python scripts/phase4_pilot.py
fi
if [ ! -f outputs/phase4/selection_lock.json ]; then
  .venv/bin/python -m equidrift.experiments.tune
fi
.venv/bin/python -m equidrift.experiments.benchmark
.venv/bin/python scripts/phase4_report.py
