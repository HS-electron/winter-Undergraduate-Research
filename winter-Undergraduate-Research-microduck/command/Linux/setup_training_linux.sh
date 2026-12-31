#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
training_dir="$project_dir/.training"
upstream_dir="$training_dir/upstream"
upstream_commit="5cb94acc14fdaeca0e0e2b20e076b18761db0aaf"

if [[ "$(uname -s)" != Linux ]]; then
  printf '이 설치 명령은 Linux 또는 WSL2에서 실행하세요.\n' >&2
  exit 1
fi

mkdir -p -- "$training_dir"
if [[ ! -e "$upstream_dir" ]]; then
  git clone https://github.com/pollen-robotics/microduck_rl.git "$upstream_dir"
  git -C "$upstream_dir" checkout --detach "$upstream_commit"
fi
if [[ ! -d "$upstream_dir/.git" ]] ||
   [[ "$(git -C "$upstream_dir" rev-parse HEAD)" != "$upstream_commit" ]] ||
   ! git -C "$upstream_dir" diff --quiet HEAD; then
  printf '공식 소스 사본에 다른 버전 또는 변경사항이 있습니다. 확인할 경로: %s\n' "$upstream_dir" >&2
  exit 1
fi

# Set the target explicitly because the container may define a shared environment.
env -u VIRTUAL_ENV -u PYTHONPATH -u PYTHONHOME \
  UV_PROJECT_ENVIRONMENT="$training_dir/venv" UV_CACHE_DIR="$training_dir/uv-cache" \
  uv sync --project "$upstream_dir" --python 3.12 --locked --no-dev

printf '학습 Python: %s\n' "$training_dir/venv/bin/python"
