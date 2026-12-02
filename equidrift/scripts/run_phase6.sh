#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=src
.venv/bin/python scripts/build_phase6.py
.venv/bin/python scripts/finalize_phase6.py
