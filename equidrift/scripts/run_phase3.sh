#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=src
mkdir -p outputs/phase3
.venv/bin/python -m pytest -q --junitxml=outputs/phase3/tests.xml
.venv/bin/python scripts/run_phase3.py
.venv/bin/python scripts/phase3_report.py
