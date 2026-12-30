#!/bin/bash

set -e

cd "${MICRODUCK_ROOT:-$HOME/Desktop/microduck_rl}"

CHECKPOINT="$1"
ONNX_FILE="$2"

export PYTHONPATH="$PWD/src"

uv run --no-sync python scripts/export.py \
  Mjlab-Velocity-Flat-MicroDuck \
  --checkpoint-file "$CHECKPOINT" \
  --device cpu \
  --num-envs 1 \
  --onnx-file "$ONNX_FILE"
