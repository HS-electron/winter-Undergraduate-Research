"""Start a fresh PPO run on the team's MuJoCo walking model."""

import argparse
from contextlib import redirect_stderr, redirect_stdout
import os
from pathlib import Path
import sys


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("cpu-smoke", "gpu"))
    parser.add_argument("--num-envs", type=positive_int)
    parser.add_argument("--iterations", type=positive_int)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if not 0 <= args.seed < 2**32:
        parser.error("--seed must be between 0 and 4294967295")
    if args.mode == "cpu-smoke":
        num_envs = args.num_envs or 4
        iterations = args.iterations or 1
        os.environ["CUDA_VISIBLE_DEVICES"] = ""
    else:
        if args.num_envs is None or args.iterations is None:
            parser.error("gpu mode requires --num-envs and --iterations")
        num_envs, iterations = args.num_envs, args.iterations
        os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")

    project_dir = Path(__file__).resolve().parents[2]
    training_dir = project_dir / ".training"
    if Path(sys.prefix).resolve() != training_dir / "venv":
        parser.error("use command/Linux/train_linux.sh to select the project's Python environment")

    sys.path.insert(0, str(project_dir))
    from experiment_logging.records import export_scalars, file_info, git_commit, new_run, write_json

    import torch
    from mjlab.scripts.train import TrainConfig, run_train
    from mjlab_microduck.robot import microduck_constants

    if args.mode == "gpu" and not torch.cuda.is_available():
        parser.error("CUDA is unavailable in the project environment; check the NVIDIA driver and CUDA_VISIBLE_DEVICES")

    task_id = "Mjlab-Velocity-Flat-MicroDuck"
    config = TrainConfig.from_task(task_id)
    robot = config.env.scene.entities["robot"]
    load_walk_spec = robot.spec_fn
    if load_walk_spec is not microduck_constants.get_walk_spec:
        raise RuntimeError(f"{task_id} is no longer using the expected walking model loader")

    robot_xml = project_dir / "microduck/model/src/mjlab_microduck/robot/microduck/robot_walk.xml"
    microduck_constants.MICRODUCK_WALK_XML = robot_xml

    def load_team_robot():
        spec = load_walk_spec()
        print(f"Team XML loaded: {robot_xml}", flush=True)
        return spec

    robot.spec_fn = load_team_robot
    config.env.scene.num_envs = num_envs
    config.agent.max_iterations = iterations
    config.agent.resume = False
    config.agent.seed = args.seed
    config.env.seed = args.seed

    run_dir = new_run("training", args.mode)
    write_json(run_dir / "metadata.json", {
        "kind": "ppo_training",
        "task": task_id,
        "seed": args.seed,
        "mode": args.mode,
        "num_envs": num_envs,
        "iterations": iterations,
        "resume": False,
        "robot_xml": file_info(robot_xml),
        "project_commit": git_commit(project_dir),
        "upstream_commit": git_commit(training_dir / "upstream"),
        "upstream_lock": file_info(training_dir / "upstream/uv.lock"),
    })
    log_path = run_dir / "train.log"
    print(f"Team XML: {robot_xml}", flush=True)
    print(f"Training log: {log_path}", flush=True)
    print(f"Checkpoint directory: {run_dir}", flush=True)
    with log_path.open("w", encoding="utf-8", buffering=1) as log:
        with redirect_stdout(log), redirect_stderr(log):
            print(f"Fresh training: task={task_id}, envs={num_envs}, iterations={iterations}, resume=False")
            run_train(task_id, config, run_dir)
    if export_scalars(run_dir):
        print(f"Training metrics: {run_dir / 'training_metrics.csv'}", flush=True)
    checkpoints = sorted(run_dir.glob("model_*.pt"))
    if not checkpoints:
        raise RuntimeError(f"No checkpoints written to {run_dir}")
    print(f"Checkpoints saved under {run_dir}", flush=True)


if __name__ == "__main__":
    main()
