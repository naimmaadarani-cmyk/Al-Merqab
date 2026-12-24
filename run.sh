#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if [ ! -x "venv/bin/python" ]; then
  echo "[Al-Merqab 1.0.0] First run: creating venv and installing requirements..."
  python3 -m venv venv
  venv/bin/python -m pip install --upgrade pip
  venv/bin/python -m pip install -r requirements.txt
  echo "[Al-Merqab] Checking optional cloud requirements..."
  venv/bin/python -m pip install -r requirements-cloud.txt || \
    echo "[Al-Merqab] WARN: cloud driver unavailable - local mode only"
fi

exec venv/bin/python main.pyw
