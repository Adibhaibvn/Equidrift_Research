#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=src
mkdir -p outputs/phase2
.venv/bin/python -m pytest -q --junitxml=outputs/phase2/tests.xml
.venv/bin/python -m equidrift.method.demo --config config/method.yaml
.venv/bin/python scripts/phase2_report.py
