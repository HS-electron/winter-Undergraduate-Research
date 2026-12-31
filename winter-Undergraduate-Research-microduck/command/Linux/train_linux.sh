#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
training_dir="$project_dir/.training"
training_python="$training_dir/venv/bin/python"

if [[ ! -x "$training_python" ]]; then
  printf '먼저 bash "%s/command/Linux/setup_training_linux.sh" 를 실행하세요.\n' "$project_dir" >&2
  exit 1
fi

# Python isolated mode ignores PYTHONPATH and user site-packages.
export WANDB_MODE=offline
export WANDB_DIR="$training_dir"
export WARP_CACHE_PATH="$training_dir/warp-cache"
exec "$training_python" -I -B -u "$project_dir/command/Linux/train_team_model.py" "$@"
