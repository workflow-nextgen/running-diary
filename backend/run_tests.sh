#!/usr/bin/env bash
# Ejecuta los tests del proyecto. Lo invoca el job `unit-tests` del pipeline.
set -euo pipefail

python3 -m pip install --quiet -r src/requirements.txt pytest httpx
python3 -m pytest tests -v
