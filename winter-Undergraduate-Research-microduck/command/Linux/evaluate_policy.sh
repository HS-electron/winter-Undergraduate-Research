#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
training_python="$project_dir/.training/venv/bin/python"
if [[ ! -x "$training_python" ]]; then
  printf '먼저 bash command/Linux/setup_training_linux.sh 를 실행하세요.\n' >&2
  exit 1
fi
exec "$training_python" -I -B -u "$project_dir/experiment_logging/evaluate_policy.py" "$@"
