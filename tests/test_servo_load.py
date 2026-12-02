import math
import hashlib
import json

import mujoco
import numpy as np
import pytest

from sim.servo_load import ServoEnvelope, default_envelope, load_model, LoadMonitor, run_stand
from sim.twin import load_model as baseline_model
from sim.manifest import REPO_ROOT


def bench(envelope):
    spec=mujoco.MjSpec.from_string('''<mujoco><option timestep=".002" integrator="implicitfast" gravity="0 0 0"/>
      <worldbody><body><joint name="j" type="hinge" range="0 90"/><geom type="capsule" fromto="0 0 0 .04 0 0" size=".005" mass=".1"/></body></worldbody>
      <actuator><position name="servo" joint="j" kp=".6" ctrlrange="0 1.570796"/></actuator></mujoco>''')
    envelope.apply(spec.actuators[0],.6)
    model=spec.compile()
    return model,mujoco.MjData(model)


def test_force_speed_voltage_and_backdrive_bounds():
    e=default_envelope()
    m,d=bench(e)
    d.ctrl[0]=.1;mujoco.mj_forward(m,d)
    assert d.actuator_force[0]==pytest.approx(.06)  # V/rad gain conversion, not Nm/rad passed directly.
    d.ctrl[0]=1.5
    for speed,fraction in [(0,1),(.5,.5),(1,0),(-2,1)]:
        d.qvel[0]=speed*e.no_load_speed_rad_s;mujoco.mj_forward(m,d)
        assert d.actuator_force[0]==pytest.approx(e.stall_torque_Nm*fraction,abs=1e-10)
    weak=default_envelope(voltage=2.4,strength=.5)
    m,d=bench(weak);d.ctrl[0]=1.5;mujoco.mj_forward(m,d)
    assert d.actuator_force[0]==pytest.approx(.176*.25)
    assert weak.no_load_speed_rad_s==pytest.approx(e.no_load_speed_rad_s*.5)


def test_overload_can_stay_short_of_target_and_accumulate_effort_without_motion():
    e=default_envelope();m,d=bench(e);monitor=LoadMonitor(m,e)
    d.ctrl[0]=1.5;d.qfrc_applied[0]=-2*e.stall_torque_Nm
    for _ in range(2000):
        mujoco.mj_step(m,d);monitor.update(d,m.opt.timestep)
    assert d.qpos[0]<.01
    assert abs(d.qvel[0])<1e-4
    assert monitor.blocked_s[0]>3
    assert monitor.effort_squared_s[0]>3
    assert abs(d.actuator_force[0])<=e.stall_torque_Nm+1e-10


@pytest.mark.parametrize('design',[None,'upstream-v117'])
def test_payload_changes_mass_com_and_inertia_without_changing_baseline(design):
    base=baseline_model(design);bid=mujoco.mj_name2id(base,mujoco.mjtObj.mjOBJ_BODY,'torso')
    p=np.array([.01,0,.06]);mass=.3
    loaded=load_model(design,payload_kg=mass,payload_position_m=p)
    assert loaded.body_mass.sum()==pytest.approx(base.body_mass.sum()+mass)
    expected=(base.body_mass[bid]*base.body_ipos[bid]+mass*p)/(base.body_mass[bid]+mass)
    assert loaded.body_ipos[bid]==pytest.approx(expected)
    assert loaded.body_inertia[bid].sum()>base.body_inertia[bid].sum()
    def tensor(model):
        rotation=np.empty(9);mujoco.mju_quat2Mat(rotation,model.body_iquat[bid]);rotation=rotation.reshape(3,3)
        return rotation@np.diag(model.body_inertia[bid])@rotation.T
    wanted=tensor(base)
    for m,point in [(base.body_mass[bid],base.body_ipos[bid]),(mass,p)]:
        delta=point-expected;wanted+=m*(np.dot(delta,delta)*np.eye(3)-np.outer(delta,delta))
    # MuJoCo re-diagonalises the full inertia tensor with finite tolerance.
    assert tensor(loaded)==pytest.approx(wanted,abs=1e-10)
    assert baseline_model(design).body_mass==pytest.approx(base.body_mass)


def test_added_load_can_prevent_standing_with_same_weak_servo_profile():
    # A declared stress-test profile, NOT an estimate of the actual student servo.
    light=run_stand(strength=.2,seconds=6)
    loaded=run_stand(strength=.2,payload_kg=.3,seconds=6)
    feet=[light['joint_order'].index(j) for j in ['R4','R3','L3','L4']]
    assert max(abs(light['final']['error_deg'][i]) for i in feet)<1
    assert min(abs(loaded['final']['error_deg'][i]) for i in feet)>60
    assert min(loaded['final']['blocked_s'][i] for i in feet)>3
    assert loaded['samples'][-1]['height_m']<light['samples'][-1]['height_m']-.02
    assert not loaded['temperature_prediction']
    assert all(abs(v)<=loaded['stall_torque_Nm']+1e-9 for frame in loaded['samples'] for v in frame['torque_Nm'])


def test_force_is_geometry_dependent_not_a_single_robot_weight_rating():
    e=default_envelope()
    assert e.force_equivalent_N(.04)==pytest.approx(4.4)
    assert e.force_equivalent_N(.02)==pytest.approx(8.8)
    assert e.force_equivalent_N(0) is None


def test_mobile_replay_records_current_source_provenance():
    document=json.loads((REPO_ROOT/'web/public/servo-load/cases.json').read_text())
    assert len(document['cases'])==6
    assert len(document['source_hashes'])==7
    for name,digest in document['source_hashes'].items():
        assert hashlib.sha256((REPO_ROOT/name).read_bytes()).hexdigest()==digest, name
    assert all(not case['temperature_prediction'] for case in document['cases'])


@pytest.mark.parametrize('field,value',[('supply_voltage_v',0),('strength_scale',-1),('nominal_stall_torque_Nm',math.nan)])
def test_invalid_envelope_is_rejected(field,value):
    values=vars(default_envelope())|{field:value}
    with pytest.raises(ValueError):ServoEnvelope(**values)
