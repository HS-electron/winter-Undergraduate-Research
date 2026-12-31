#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
training_dir="$project_dir/.training"
training_python="$training_dir/venv/bin/python"
if [[ $# -lt 1 || "$1" != *.onnx || ! -f "$1" ]]; then
  printf '사용법: bash command/Linux/run_policy.sh POLICY.onnx [추론 옵션]\n' >&2
  exit 1
fi
if [[ ! -x "$training_python" ]]; then
  printf '먼저 bash command/Linux/setup_training_linux.sh 를 실행하세요.\n' >&2
  exit 1
fi

policy="$(realpath -- "$1")"
shift
if [[ -z "${DISPLAY:-}" && -f "$training_dir/display/display.env" ]]; then
  source "$training_dir/display/display.env"
  export LIBGL_ALWAYS_SOFTWARE=1
fi
if [[ -z "${DISPLAY:-}" ]]; then
  printf 'MuJoCo Viewer를 열려면 X11 화면 연결 또는 실행 중인 noVNC 화면이 필요합니다.\n' >&2
  exit 1
fi
scene="$project_dir/microduck/model/src/mjlab_microduck/robot/microduck/scene.xml"
exec env -u MUJOCO_GL "$training_python" -I -B -u \
  "$project_dir/microduck/inference/scripts/infer_policy.py" \
  --scene "$scene" --walking "$policy" --new-cmd-obs --lin-vel-x 0.10 "$@"
