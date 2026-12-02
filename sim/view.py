"""Interactive native viewer for a named model (default: the course twin).

Linux:  uv run python sim/view.py [--design NAME] [--pose rest|stand]
macOS:  uv run mjpython sim/view.py [--design NAME] [--pose rest|stand]   (mjpython required)

NAME is a printing design from manifest/twin.yaml, or upstream-v117 for the
upstream-body baseline (models/sesame.xml).

Opens the MuJoCo viewer with the servo controls set to the named manifest
pose (default: stand). Use the viewer's Control pane to move individual
joints; actuator index = firmware servo channel.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # repo root

import mujoco
import mujoco.viewer

from sim.manifest import load_manifest
from sim.twin import model_path


def main() -> None:
    manifest = load_manifest()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pose",
        default="stand",
        choices=sorted(manifest.raw["poses"]),
        help="manifest pose to command at startup (default: stand)",
    )
    parser.add_argument("--design", help="model name (default: the course twin)")
    servo_group = parser.add_mutually_exclusive_group()
    servo_group.add_argument('--servo-load', action='store_true', help='finite-voltage servos (now the default; retained for compatibility)')
    servo_group.add_argument('--legacy-servos', action='store_true', help='explicitly replay the original position-actuator baseline')
    parser.add_argument('--payload-kg', type=float, default=0)
    parser.add_argument('--voltage', type=float)
    parser.add_argument('--strength', type=float, default=1, help='scenario multiplier, not a measured servo rating')
    args = parser.parse_args()

    if not args.legacy_servos:
        from sim.servo_load import load_model, default_envelope
        envelope = default_envelope(args.voltage,args.strength)
        model = load_model(args.design,args.payload_kg,envelope=envelope)
        print(f'Nominal DC servo envelope: {envelope.stall_torque_Nm:.4f} N m; thermal prediction unavailable')
    else:
        if args.payload_kg or args.voltage is not None or args.strength != 1:
            parser.error('Load settings require the default finite-voltage model')
        model = mujoco.MjModel.from_xml_path(str(model_path(args.design)))
    data = mujoco.MjData(model)
    pose = manifest.pose_internal(args.pose)
    data.ctrl[:] = [pose[j.name] for j in manifest.joints]
    print(f"commanding pose '{args.pose}':")
    for j in manifest.joints:
        print(f"  ch{j.channel} {j.name:<2} ({j.leg} {j.role}): "
              f"{manifest.to_firmware(j, pose[j.name]):6.1f}° fw / {pose[j.name]:+.3f} rad")
    mujoco.viewer.launch(model, data)


if __name__ == "__main__":
    main()
