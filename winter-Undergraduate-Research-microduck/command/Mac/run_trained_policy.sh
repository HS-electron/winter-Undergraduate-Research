#!/bin/bash

set -e

cd "${MICRODUCK_ROOT:-$HOME/Desktop/microduck_rl}"

MODEL="$1"
CSV_FILE="$2"
VELOCITY="${3:-0.2}"

export PYTHONPATH="$PWD/src"

uv run --no-sync mjpython scripts/infer_policy.py \
  --walking "$MODEL" \
  --new-cmd-obs \
  --lin-vel-x "$VELOCITY" \
  --save-csv "$CSV_FILE"
