"""Export one-way, sagittal torso tilt from the existing Sesame stand bench."""
import json
import math
from pathlib import Path

import mujoco

from sim.manifest import load_manifest
from sim.twin import model_path


def main():
    path = model_path()
    model = mujoco.MjModel.from_xml_path(str(path))
    data = mujoco.MjData(model)
    manifest = load_manifest()
    stand = manifest.pose_internal("stand")
    data.ctrl[:] = [stand[j.name] for j in manifest.joints]
    samples = []
    for _ in range(round(4 / model.opt.timestep)):
        mujoco.mj_step(model, data)
        up = data.body("torso").xmat.reshape(3, 3)[2]
        samples.append(round(math.degrees(math.atan2(-up[0], up[2])), 5))
    out = Path(__file__).resolve().parents[1] / "web/public/cup/motion.json"
    out.write_text(json.dumps(dict(model=path.stem, dt=model.opt.timestep, pitch=samples)) + "\n")


if __name__ == "__main__":
    main()
