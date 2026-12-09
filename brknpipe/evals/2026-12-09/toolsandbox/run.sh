#!/bin/sh
set -eu
cd "$(dirname "$0")"
PYTHON=$(command -v python)
DEPS=${TS_DEPS:-$PWD/deps}
env -i PATH="$PATH" LC_ALL=C.UTF-8 TZ=UTC PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
    PYTHONPATH="$DEPS:$PWD/upstream" OPENBLAS_NUM_THREADS=1 POLARS_MAX_THREADS=1 \
    timeout 90s "$PYTHON" "$PWD/replay.py" "$PWD/${1:-run-01}"
