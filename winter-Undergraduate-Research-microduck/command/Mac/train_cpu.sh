#!/bin/bash

set -e

cd "${MICRODUCK_ROOT:-$HOME/Desktop/microduck_rl}"

export WANDB_MODE=offline
export PYTHONPATH="$PWD/src"

uv run --no-sync train Mjlab-Velocity-Flat-MicroDuck \
  --gpu-ids None \
  --env.scene.num-envs 4 \
  --agent.max_iterations 200 \
  --agent.save-interval 50 \
  --agent.run-name cpu_walk_200
