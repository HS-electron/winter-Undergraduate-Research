"""Record seeded standing and forward-walking MuJoCo rollouts from an ONNX policy."""

import argparse
import csv
import math
from importlib.metadata import distribution
import json
from pathlib import Path
import sys

import mujoco
import numpy as np

# The launcher uses Python isolated mode. Only these two project-local imports
# need an explicit search path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from records import PROJECT, file_info, git_commit, new_run, seed_value, write_json

sys.path.insert(0, str(PROJECT / "microduck/inference/scripts"))
import infer_policy as inference


def ground_contacts(model, data, floor, feet):
    forces = dict.fromkeys(feet.values(), 0.0)
    points_x = []
    wrench = np.zeros(6)
    for index, contact in enumerate(data.contact):
        first, second = map(int, contact.geom)
        if floor not in (first, second):
            continue
        foot = feet.get(second if first == floor else first)
        if foot is None:
            continue
        mujoco.mj_contactForce(model, data, index, wrench)
        if wrench[0] > 0:
            # The scene has a horizontal plane; its contact normal is vertical.
            forces[foot] += float(wrench[0])
            points_x.append(float(contact.pos[0]))
    return forces, points_x


def evaluate(scene, onnx, seed, command, seconds, path):
    physics_dt = 0.005
    decimation = 4
    control_dt = physics_dt * decimation
    motor_model = inference.load_bam_model(inference.BAM_KP_FW, 7.4, None)
    model, data, controller, joints = inference.load_mujoco_with_bam(
        str(scene), motor_model, physics_dt, 0.10, inference.BAM_VIN_MIN,
    )
    policy = inference.PolicyInference(
        model, data, bam_ctrl=controller, walking_onnx_path=str(onnx),
        new_cmd_obs=True, use_projected_gravity=True,
    )
    metadata = policy.walking_session.get_modelmeta().custom_metadata_map
    if "joint_names" in metadata and metadata["joint_names"].split(",") != joints:
        raise ValueError("ONNX joint order does not match the team model")
    policy.set_vel_cmd(command)
    policy.set_mouth(inference.MOUTH_CLOSED)
    data.joint("trunk_base_freejoint").qpos[2] = 0.125
    data.qpos[policy.joint_qpos_indices] = policy.default_pose
    data.joint("mouth").qpos[0] = policy.mouth_cmd
    mujoco.mj_forward(model, data)

    controller.reset(data.qpos)
    policy.bam_delay = inference.BamCommandDelay(
        inference.BAM_DELAY_MIN_LAG, inference.BAM_DELAY_MAX_LAG, seed=seed,
    )
    policy.bam_delay.reset(policy.full_targets(policy.default_pose))
    policy.set_position_targets(policy.default_pose)

    trunk = model.body("trunk_base").id
    floor = model.geom("floor").id
    feet = {model.geom(f"{side}_foot_collision").id: side for side in ("left", "right")}
    actuator_ids = [model.actuator(joint).id for joint in joints]
    velocity = np.zeros(6)
    first_fall = None
    forward_speeds = []
    min_height = math.inf
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = None
        for step in range(math.ceil(seconds / control_dt)):
            action = policy.infer()
            if not np.isfinite(action).all():
                raise RuntimeError(f"Policy produced non-finite actions at step {step}")
            policy.apply_action(action)
            for _ in range(decimation):
                policy.bam_delay.apply(controller)
                controller.update()
                mujoco.mj_step(model, data)
            mujoco.mj_forward(model, data)
            if not np.isfinite(data.qpos).all() or not np.isfinite(data.qvel).all():
                raise RuntimeError(f"Simulation became non-finite at step {step}")

            mujoco.mj_objectVelocity(model, data, mujoco.mjtObj.mjOBJ_BODY, trunk, velocity, 1)
            rotation = data.xmat[trunk].reshape(3, 3)
            tilt = math.degrees(math.acos(float(np.clip(rotation[2, 2], -1.0, 1.0))))
            pitch = math.degrees(math.atan2(-rotation[2, 0], math.hypot(rotation[0, 0], rotation[1, 0])))
            time_s, height = float(data.time), float(data.xpos[trunk, 2])
            if first_fall is None and tilt >= 60:
                first_fall = time_s
            if first_fall is None:
                forward_speeds.append(float(velocity[3]))
            min_height = min(min_height, height)
            forces, points_x = ground_contacts(model, data, floor, feet)
            row = {
                "step": step + 1, "time_s": time_s, "seed": seed,
                "command_forward_mps": command, "forward_mps": velocity[3],
                "lateral_mps": velocity[4], "yaw_rate_rad_s": velocity[2],
                "trunk_height_m": height, "trunk_pitch_deg": pitch, "trunk_tilt_deg": tilt,
                "fell_over": first_fall is not None,
                "com_world_x_m": data.subtree_com[trunk, 0],
                "com_world_y_m": data.subtree_com[trunk, 1],
                "support_world_x_min_m": min(points_x) if points_x else "",
                "support_world_x_max_m": max(points_x) if points_x else "",
                "left_contact": forces["left"] > 0, "left_vertical_force_n": forces["left"],
                "right_contact": forces["right"] > 0, "right_vertical_force_n": forces["right"],
            }
            for index, (joint, actuator) in enumerate(zip(joints, actuator_ids, strict=True)):
                row[f"{joint}_target_rad"] = policy.bam_delay.command[index]
                row[f"{joint}_delayed_target_rad"] = controller.q_target[index]
                row[f"{joint}_position_rad"] = data.joint(joint).qpos[0]
                row[f"{joint}_torque_nm"] = data.actuator_force[actuator]
            if writer is None:
                writer = csv.DictWriter(stream, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)

    return {
        "seed": seed, "command_forward_mps": command, "elapsed_s": time_s,
        "first_fall_s": first_fall, "min_trunk_height_m": min_height,
        "mean_forward_before_fall_mps": float(np.mean(forward_speeds)) if forward_speeds else None,
        "csv": path.name,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("onnx", type=Path)
    parser.add_argument("--seed", type=seed_value, action="append")
    parser.add_argument("--seconds", type=float, default=8.0)
    parser.add_argument("--walk-speed", type=float, default=0.10)
    args = parser.parse_args()
    if args.onnx.suffix != ".onnx" or not args.onnx.is_file():
        parser.error("provide an existing .onnx policy")
    if not math.isfinite(args.seconds) or args.seconds < 0.02:
        parser.error("--seconds must be finite and at least 0.02")
    if not math.isfinite(args.walk_speed) or not 0 < args.walk_speed <= 0.3:
        parser.error("--walk-speed must be above 0 and at most 0.3 m/s")
    import onnx

    metadata = {entry.key: entry.value for entry in onnx.load(str(args.onnx), load_external_data=False).metadata_props}
    scene = PROJECT / "microduck/model/src/mjlab_microduck/robot/microduck/scene.xml"
    seeds = list(dict.fromkeys(args.seed or [42]))
    run = new_run("evaluation", args.onnx.stem)
    write_json(run / "metadata.json", {
        "kind": "mujoco_policy_evaluation", "policy": file_info(args.onnx),
        "scene": file_info(scene), "robot_xml": file_info(scene.with_name("robot_groundcontact.xml")),
        "project_commit": git_commit(PROJECT), "mujoco_version": mujoco.__version__,
        "bam_source": json.loads(distribution("better-actuator-models").read_text("direct_url.json") or "{}"),
        "policy_metadata": {key: metadata[key] for key in (
            "checkpoint", "checkpoint_sha256", "task_id", "layout",
        ) if key in metadata},
        "seeds": seeds, "seed_controls": "BAM command delay", "seconds_per_case": args.seconds,
        "control_hz": 50, "fall_tilt_deg": 60, "forward_commands_mps": [0.0, args.walk_speed],
    })
    print(f"Evaluation logs: {run}", flush=True)
    summaries = []
    for seed in seeds:
        for case, command in (("stand", 0.0), ("walk", args.walk_speed)):
            result = evaluate(scene, args.onnx, seed, command, args.seconds, run / f"{case}-seed{seed}.csv")
            summaries.append(dict(case=case, **result))
    with (run / "summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summaries[0]))
        writer.writeheader()
        writer.writerows(summaries)
    print(f"Summary: {run / 'summary.csv'}", flush=True)


if __name__ == "__main__":
    main()
