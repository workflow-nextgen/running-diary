#!/usr/bin/env bash
# Ejecuta los tests del proyecto. Lo invoca el job `unit-tests` del pipeline.
set -euo pipefail

python3 -m pip install --quiet pytest
python3 -m pytest tests -v
