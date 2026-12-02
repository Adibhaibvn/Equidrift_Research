#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=src
export MPLCONFIGDIR="$PWD/outputs/phase5/matplotlib_config"
mkdir -p outputs/phase5
.venv/bin/python -m pytest -q --junitxml=outputs/phase5/tests.xml
.venv/bin/python scripts/run_phase5.py
.venv/bin/python scripts/phase5_report.py
