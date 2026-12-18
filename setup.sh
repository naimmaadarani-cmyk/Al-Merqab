#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "=== Jozoor 1.0.0 - Setup ==="
python3 -m venv venv
venv/bin/python -m pip install --upgrade pip
venv/bin/python -m pip install -r requirements.txt
echo "Setup done. Run: ./run.sh"
