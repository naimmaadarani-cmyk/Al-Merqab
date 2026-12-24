#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "=== Al-Merqab 1.0.0 - Setup ==="
python3 -m venv venv
venv/bin/python -m pip install --upgrade pip
venv/bin/python -m pip install -r requirements.txt
echo "Installing optional cloud driver (libsql)..."
venv/bin/python -m pip install -r requirements-cloud.txt || \
  echo "WARN: cloud driver unavailable - local mode only"
echo "Setup done. Run: ./run.sh"
