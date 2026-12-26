#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python scripts/check_source.py
python -m pytest tests/ -q
