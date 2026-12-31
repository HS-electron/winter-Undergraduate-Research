#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
training_dir="$project_dir/.training"
training_python="$training_dir/venv/bin/python"
if [[ $# -lt 1 || $# -gt 2 || "$1" != *.pt || ! -f "$1" ]]; then
  printf '사용법: bash command/Linux/export_policy.sh CHECKPOINT.pt [POLICY.onnx]\n' >&2
  exit 1
fi
if [[ ! -x "$training_python" ]]; then
  printf '먼저 bash command/Linux/setup_training_linux.sh 를 실행하세요.\n' >&2
  exit 1
fi

checkpoint="$(realpath -- "$1")"
onnx="$(realpath -m -- "${2:-${checkpoint%.pt}.onnx}")"
if [[ "$onnx" != *.onnx || ! -d "$(dirname -- "$onnx")" ]]; then
  printf '기존 폴더에 출력할 .onnx 경로를 지정하세요.\n' >&2
  exit 1
fi
cd -- "$training_dir/upstream"
export WANDB_MODE=offline WANDB_DIR="$training_dir" WARP_CACHE_PATH="$training_dir/warp-cache"
export CUDA_VISIBLE_DEVICES=""
exec "$training_python" -I -B -u - "$project_dir" "$checkpoint" "$onnx" <<'PY'
from pathlib import Path
import sys

from mjlab_microduck.export import ExportConfig, run_export
from mjlab_microduck.robot import microduck_constants

project, checkpoint, onnx = sys.argv[1:]
robot_xml = Path(project) / "microduck/model/src/mjlab_microduck/robot/microduck/robot_walk.xml"
microduck_constants.MICRODUCK_WALK_XML = robot_xml
print(f"Team XML: {robot_xml}", flush=True)
run_export(
    "Mjlab-Velocity-Flat-MicroDuck",
    ExportConfig(checkpoint_file=checkpoint, onnx_file=onnx, num_envs=1, device="cpu"),
)
PY
