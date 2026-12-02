"""Finite-voltage, torque-limited load studies on the existing rigid-body twin.

Uses MuJoCo 3.10's built-in DC motor, not a pose overwrite or a second physics
engine. Base generated twins remain unchanged. All actuator values are nominal;
no thermal parameters or melting temperatures are invented.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path

import mujoco
import numpy as np
import yaml

from sim.manifest import REPO_ROOT, load_manifest
from sim.twin import load_spec, model_path


def load_profile():
    return yaml.safe_load((REPO_ROOT/'manifest/servo-load.yaml').read_text())


@dataclass(frozen=True)
class ServoEnvelope:
    nominal_voltage_v: float
    nominal_stall_torque_Nm: float
    nominal_no_load_speed_rad_s: float
    supply_voltage_v: float
    strength_scale: float = 1.0

    def __post_init__(self):
        for value in vars(self).values():
            if not math.isfinite(value) or value <= 0:
                raise ValueError('Servo parameters must be finite and positive')

    @property
    def stall_torque_Nm(self):
        return self.nominal_stall_torque_Nm*self.strength_scale*self.supply_voltage_v/self.nominal_voltage_v

    @property
    def no_load_speed_rad_s(self):
        return self.nominal_no_load_speed_rad_s*self.supply_voltage_v/self.nominal_voltage_v

    def force_equivalent_N(self, moment_arm_m):
        if not math.isfinite(moment_arm_m) or moment_arm_m < 0:
            raise ValueError('Moment arm must be finite and nonnegative')
        # Alignment with the load is not an infinite whole-robot capacity.
        return self.stall_torque_Nm/moment_arm_m if moment_arm_m > 1e-6 else None

    def apply(self, actuator, kp_Nm_per_rad):
        # In the pinned MuJoCo 3.10 API the position controller gain is voltage
        # per radian. Convert the existing torque gain by R/K = V_nom/tau_stall.
        nominal_torque = self.nominal_stall_torque_Nm*self.strength_scale
        actuator.set_to_dcmotor(
            motorconst=[0, 0], resistance=0,
            nominal=[self.nominal_voltage_v, nominal_torque, self.nominal_no_load_speed_rad_s],
            saturation=[self.stall_torque_Nm, 0, 0],
            controller=[kp_Nm_per_rad*self.nominal_voltage_v/nominal_torque, 0, 0, 0, 0, self.supply_voltage_v],
            input_mode=1,  # MuJoCo 3.10: position. No dependency upgrade needed.
        )


def default_envelope(voltage=None, strength=1.0):
    servo = load_manifest().raw['servo_model']
    reference_voltage = load_profile()['nominal_voltage_v']
    return ServoEnvelope(reference_voltage, servo['stall_torque_Nm_at_4v8'],
                         math.radians(60)/servo['speed_s_per_60deg_at_4v8'],
                         reference_voltage if voltage is None else voltage, strength)


def add_payload(spec, base_model, mass_kg, position_m):
    """Add a torso-fixed point payload with correct combined COM/inertia."""
    position = np.asarray(position_m, dtype=float)
    if not math.isfinite(mass_kg) or mass_kg < 0 or position.shape != (3,) or not np.isfinite(position).all():
        raise ValueError('Payload needs nonnegative mass and three finite body-local coordinates')
    if mass_kg == 0:
        return
    bid = mujoco.mj_name2id(base_model, mujoco.mjtObj.mjOBJ_BODY, 'torso')
    mass = base_model.body_mass[bid]
    center = base_model.body_ipos[bid].copy()
    combined = (mass*center+mass_kg*position)/(mass+mass_kg)
    rotation = np.empty(9)
    mujoco.mju_quat2Mat(rotation, base_model.body_iquat[bid])
    rotation = rotation.reshape(3,3)
    inertia = rotation @ np.diag(base_model.body_inertia[bid]) @ rotation.T
    for m, p in [(mass, center), (mass_kg, position)]:
        delta = p-combined
        inertia += m*(np.dot(delta,delta)*np.eye(3)-np.outer(delta,delta))
    body = spec.body('torso')
    body.explicitinertial = True
    body.mass = mass+mass_kg
    body.ipos = combined
    body.iquat = [1,0,0,0]  # fullinertia below is in the body frame.
    body.inertia = [0,0,0]
    body.fullinertia = [inertia[0,0],inertia[1,1],inertia[2,2],inertia[0,1],inertia[0,2],inertia[1,2]]


def load_model(design=None, payload_kg=0.0, payload_position_m=(0,0,.06), envelope=None):
    envelope = envelope or default_envelope()
    spec = mujoco.MjSpec.from_file(str(model_path(design)))
    spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    baseline = spec.compile()
    add_payload(spec, baseline, payload_kg, payload_position_m)
    kp = float(load_spec()['actuator']['kp_Nm_per_rad'])
    damping = float(load_profile()['mechanical_joint_damping_Nm_s_per_rad'])
    for actuator in spec.actuators:
        envelope.apply(actuator, kp)
        # Do not double-count the old motor-speed line as passive joint damping.
        spec.joint(actuator.target).damping = [damping, 0, 0]
    return spec.compile()


class LoadMonitor:
    def __init__(self, model, envelope):
        self.model, self.envelope = model, envelope
        self.joints = model.actuator_trnid[:,0].copy()
        self.qpos = model.jnt_qposadr[self.joints]
        self.dofs = model.jnt_dofadr[self.joints]
        self.blocked_s = np.zeros(model.nu)
        self.consecutive_s = np.zeros(model.nu)
        self.max_consecutive_s = np.zeros(model.nu)
        self.effort_squared_s = np.zeros(model.nu)
        self.rule = load_profile()['blocked_detection']
        self.latest = None

    def update(self, data, dt):
        if not math.isfinite(dt) or dt <= 0:
            raise ValueError('Monitoring timestep must be finite and positive')
        torque = data.actuator_force.copy()  # gear=1 hinge actuators: N m
        error = np.degrees(data.ctrl-data.qpos[self.qpos])
        speed = np.degrees(data.qvel[self.dofs])
        fraction = np.abs(torque)/self.envelope.stall_torque_Nm
        blocked = ((fraction >= self.rule['minimum_effort_fraction'])
                   & (np.abs(error) >= self.rule['minimum_error_deg'])
                   & (np.abs(speed) <= self.rule['maximum_speed_deg_s']))
        self.blocked_s += blocked*dt
        self.consecutive_s = np.where(blocked, self.consecutive_s+dt, 0)
        self.max_consecutive_s = np.maximum(self.max_consecutive_s,self.consecutive_s)
        self.effort_squared_s += fraction**2*dt
        self.latest = {'torque_Nm':torque.tolist(), 'effort_fraction':fraction.tolist(),
                       'error_deg':error.tolist(),'speed_deg_s':speed.tolist(),
                       'blocked':blocked.tolist(),'blocked_s':self.blocked_s.tolist(),
                       'effort_squared_s':self.effort_squared_s.tolist()}
        return self.latest


def run_stand(design=None, payload_kg=0.0, voltage=None, strength=1.0, seconds=8.0,
              payload_position_m=(0,0,.06), sample_hz=25):
    if not math.isfinite(seconds) or seconds <= 1 or not 0 < sample_hz <= 100:
        raise ValueError('Duration must exceed one second; sample rate must be in (0,100]')
    manifest = load_manifest()
    envelope = default_envelope(voltage, strength)
    model = load_model(design,payload_kg,payload_position_m,envelope)
    data = mujoco.MjData(model)
    monitor = LoadMonitor(model,envelope)
    dt = model.opt.timestep
    rest, stand = [np.array([manifest.pose_internal(p)[j.name] for j in manifest.joints]) for p in ['rest','stand']]
    data.ctrl[:] = rest
    samples = []
    interval = max(1,round(1/sample_hz/dt))
    site_names = [mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_SITE,i) for i in range(model.nsite)]
    for step in range(round(seconds/dt)):
        if data.time >= 1:
            data.ctrl[:] = stand
        mujoco.mj_step(model,data)
        metrics = monitor.update(data,dt)
        if step % interval == 0:
            samples.append({'time':round(data.time,6),'height_m':float(data.qpos[2]),
                            'sites':data.site_xpos.tolist(),'actual_deg':np.degrees(data.qpos[monitor.qpos]).tolist(),
                            'target_deg':np.degrees(data.ctrl).tolist(),**metrics})
    equivalents = {}
    for joint in manifest.joints:
        if joint.role != 'foot':
            continue
        jid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,joint.name)
        sid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_SITE,f'{joint.leg}_paw')
        lever=data.site_xpos[sid]-data.xanchor[jid]
        moment=abs(float(np.dot(data.xaxis[jid],np.cross(lever,[0,0,1]))))
        equivalents[joint.name]={'vertical_moment_arm_m':moment,
                                'isolated_joint_force_equivalent_N':envelope.force_equivalent_N(moment)}
    return {'model':'course rigid-body twin with nominal finite-voltage DC servos',
            'status':'simulated-unmeasured-parameters','design':design or 'internal-frame-s3',
            'engine':mujoco.__version__,'payload_kg':payload_kg,'payload_position_m':list(payload_position_m),
            'total_mass_kg':float(model.body_mass.sum()),'envelope':vars(envelope),
            'stall_torque_Nm':envelope.stall_torque_Nm,'temperature_prediction':False,
            'joint_order':[j.name for j in manifest.joints],'site_names':site_names,
            'force_equivalents':equivalents,'max_consecutive_blocked_s':monitor.max_consecutive_s.tolist(),
            'samples':samples,'final':monitor.latest}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--design')
    parser.add_argument('--payload-kg',type=float,default=0)
    parser.add_argument('--payload-position-m',type=float,nargs=3,default=(0,0,.06))
    parser.add_argument('--voltage',type=float,default=None)
    parser.add_argument('--strength',type=float,default=1)
    parser.add_argument('--seconds',type=float,default=8)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=run_stand(args.design,args.payload_kg,args.voltage,args.strength,args.seconds,args.payload_position_m)
    text=json.dumps(result,allow_nan=False,indent=2)+'\n'
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
    else:
        print(text,end='')


if __name__=='__main__':
    main()
