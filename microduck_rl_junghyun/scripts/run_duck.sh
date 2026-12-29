#!/bin/zsh

cd ~/Desktop/microduck_rl

export PYTHONPATH="$PWD/src"

uv run --no-sync mjpython scripts/infer_policy.py \
  --walking policies/velstand.onnx \
  --sitstand policies/alpha_sitstand.onnx \
  --new-cmd-obs
