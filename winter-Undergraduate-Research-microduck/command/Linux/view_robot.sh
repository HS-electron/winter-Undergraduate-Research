#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
training_python="$project_dir/.training/venv/bin/python"
scene="$project_dir/microduck/model/src/mjlab_microduck/robot/microduck/scene.xml"

if [[ ! -x "$training_python" ]]; then
  printf '먼저 bash "%s/command/Linux/setup_training_linux.sh" 를 실행하세요.\n' "$project_dir" >&2
  exit 1
fi

cd -- "$project_dir/.training"
if [[ -z "${DISPLAY:-}" ]]; then
  printf '화면 연결(DISPLAY)이 없어 기본 모델을 영상으로 저장합니다.\n'
  exec env MUJOCO_GL=egl "$training_python" -I -B \
    "$project_dir/command/Linux/render_robot_preview.py" "$scene" "$PWD/default-robot.mp4"
fi

exec env -u MUJOCO_GL "$training_python" -I -m mujoco.viewer --mjcf="$scene"
