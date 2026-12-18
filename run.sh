#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if [ ! -x "venv/bin/python" ]; then
  echo "[Jozoor 1.0.3] First run: creating venv and installing requirements..."
  python3 -m venv venv
  venv/bin/python -m pip install --upgrade pip
  venv/bin/python -m pip install -r requirements.txt
  echo "[Jozoor] Installing optional cloud driver (libsql)..."
  venv/bin/python -m pip install -r requirements-cloud.txt || \
    echo "[Jozoor] WARN: cloud driver unavailable - local mode only"
fi

exec venv/bin/python main.pyw
