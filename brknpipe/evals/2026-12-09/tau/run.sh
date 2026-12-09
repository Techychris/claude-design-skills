#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c input-hashes.txt
cd tau2-v0.2.0
test "$(git rev-parse HEAD)" = f8de30c298689cbe0117d76a378e7315a17e5bd8
test -z "$(git status --porcelain)"
env -i PATH=/usr/bin:/bin PYTHONPATH="$PWD/src" PYTHON_DOTENV_DISABLED=1 timeout 120 ../venv/bin/python ../replay.py
