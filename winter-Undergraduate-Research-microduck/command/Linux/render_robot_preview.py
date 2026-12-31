"""Render the default MuJoCo scene without a policy or a display server."""

from contextlib import closing
from pathlib import Path
import sys

import imageio_ffmpeg
import mujoco


def main() -> None:
    scene, output = (Path(argument) for argument in sys.argv[1:])
    model = mujoco.MjModel.from_xml_path(str(scene))
    data = mujoco.MjData(model)
    if model.nkey:
        mujoco.mj_resetDataKeyframe(model, data, 0)
    mujoco.mj_forward(model, data)

    width, height, fps = 640, 480, 30
    camera = mujoco.MjvCamera()
    camera.lookat[:] = (0.04, 0.0, 0.12)
    camera.distance = 0.52
    camera.azimuth = 135
    camera.elevation = -14

    video = imageio_ffmpeg.write_frames(str(output), (width, height), fps=fps)
    with mujoco.Renderer(model, height=height, width=width) as renderer, closing(video):
        next(video)
        renderer.update_scene(data, camera=camera)
        first_frame = renderer.render()
        for _ in range(fps):
            video.send(first_frame)
        for frame in range(1, 3 * fps + 1):
            while data.time < frame / fps:
                mujoco.mj_step(model, data)
            renderer.update_scene(data, camera=camera)
            video.send(renderer.render())

    print(f"기본 로봇 영상: {output}", flush=True)


if __name__ == "__main__":
    main()
