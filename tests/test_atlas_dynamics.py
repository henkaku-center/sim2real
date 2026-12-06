import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np
import mujoco
import pytest

spec=importlib.util.spec_from_file_location('atlas_dynamics',Path(__file__).parents[1]/'tools/export_atlas_dynamics.py')
adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)

def fixture_pack(tmp_path):
    vertices=np.array([[x,y,z] for x in [-5,5] for y in [-5,5] for z in [-5,5]]*2,dtype='<f4')
    raw=vertices.tobytes();(tmp_path/'model.bin').write_bytes(raw)
    data={'schema':'sesame-render-pack/1','units':'mm','sha256':hashlib.sha256(raw).hexdigest(),
        'buffers':{'positions':{'byteOffset':0,'length':vertices.size}},
        'parts':[{'id':'body','body':'torso','kind':'component','vertexStart':0,'vertexCount':8},
                 {'id':'link','body':'joint','kind':'component','vertexStart':8,'vertexCount':8}],
        'rig':{'names':['torso','joint'],'parents':[-1,0],'origins':{'torso':[0,0,0],'joint':[20,0,0]},
               'axes':{'joint':[0,0,1]},'scales':{'joint':1}},
        'defaultDegrees':{'joint':180}}
    (tmp_path/'model.json').write_text(json.dumps(data));return data

def test_export_roundtrip_keeps_finite_voltage_actuator_and_response(tmp_path):
    fixture_pack(tmp_path)
    model,xml,info,envelope,pack=adapter.make_model(tmp_path,{'massesKg':{'torso':.1,'joint':.02}})
    restored=mujoco.MjModel.from_xml_string(xml)
    assert model.nu==restored.nu==1
    np.testing.assert_allclose(model.actuator_forcerange,[[-envelope.stall_torque_Nm,envelope.stall_torque_Nm]])
    first=adapter.validate_stand(model,envelope,pack,seconds=.4)
    second=adapter.validate_stand(restored,envelope,pack,seconds=.4)
    assert first['finite'] and second['finite']
    assert first['maxTorqueNm']<=envelope.stall_torque_Nm*(1+1e-5)
    # MJCF serialization rounds principal axes; compare with declared tolerances.
    for key in ['finalQpos','finalQvel','finalTargetErrorDeg','effortSquaredSeconds']:
        np.testing.assert_allclose(first[key],second[key],atol=1e-5,rtol=1e-5)
    assert adapter.validate_stand(restored,envelope,pack,seconds=.4)==second
    assert info['schema']=='sesame-atlas-dynamics/1'
    assert info['modelSha256']==hashlib.sha256((tmp_path/'model.bin').read_bytes()).hexdigest()
    np.testing.assert_allclose(restored.actuator_forcerange,model.actuator_forcerange)
    assert restored.actuator_forcelimited.all()
    assert first['steps']==round(.4/model.opt.timestep)

def test_voltage_uses_the_shared_envelope_and_mass_is_explicit(tmp_path):
    fixture_pack(tmp_path)
    _,_,full,_,_=adapter.make_model(tmp_path,{'massesKg':{'torso':.1,'joint':.02},'voltage':4.8})
    _,_,half,_,_=adapter.make_model(tmp_path,{'massesKg':{'torso':.1,'joint':.02},'voltage':2.4})
    assert half['referenceServo']['stallTorqueNm']==pytest.approx(full['referenceServo']['stallTorqueNm']/2)
    with pytest.raises(ValueError,match='explicit'):
        adapter.make_model(tmp_path,{'massesKg':{'torso':.1}})
    with pytest.raises(ValueError,match='positive'):
        adapter.make_model(tmp_path,{'massesKg':{'torso':.1,'joint':-1}})


def test_fixed_body_remains_addressable_with_mass(tmp_path):
    fixture_pack(tmp_path)
    model,xml,info,_,_=adapter.make_model(tmp_path,{'massesKg':{'torso':.1,'joint':.02},'fixedBodies':['joint']})
    restored=mujoco.MjModel.from_xml_string(xml)
    assert restored.nbody==3 and restored.nu==0 and restored.njnt==1
    assert info['activeJoints']==[] and info['fixedBodies']==['joint']
    assert restored.body('joint').mass[0]==pytest.approx(.02)
    np.testing.assert_allclose(restored.body('joint').pos,[.02,0,0])
    assert restored.body_mass.sum()==pytest.approx(.12)


def test_mass_weighting_and_parallel_axis_do_not_move_all_mass_to_ornament():
    parts=[{'massKg':.99,'comMm':[0,0,0],'sizeMm':[10,10,10]},
           {'massKg':.01,'comMm':[0,0,1000],'sizeMm':[10,10,10]}]
    com,inertia=adapter.mass_properties(1,(np.zeros(3),np.ones(3)),contributions=parts)
    np.testing.assert_allclose(com,[0,0,.01],atol=1e-15)
    np.testing.assert_allclose(inertia,[.0099+1/60000,.0099+1/60000,1/60000,0,0,0],atol=1e-15)
    with pytest.raises(ValueError,match='sum'):
        adapter.mass_properties(2,(np.zeros(3),np.ones(3)),contributions=parts)


@pytest.mark.parametrize('tensor',[
    [-1,1,1,0,0,0],[1,1,3,0,0,0],[1,1,1,2,0,0],
    [1,1,float('nan'),0,0,0],[1,1,1],
])
def test_invalid_inertia_rejected(tmp_path,tensor):
    fixture_pack(tmp_path)
    with pytest.raises(ValueError,match='Inertia'):
        adapter.make_model(tmp_path,{'massesKg':{'torso':.1,'joint':.02},'inertiaKgM2':{'torso':tensor}})


@pytest.mark.parametrize('change,message',[
    (lambda p:p['rig'].update(parents=[-1,1]),'Cyclic'),
    (lambda p:p['rig'].update(parents=[-1,-1]),'one torso'),
    (lambda p:p['rig'].update(parents=[-1,-2]),'parent'),
    (lambda p:p['rig'].update(parents=[-1,99]),'parent'),
    (lambda p:p['rig']['axes'].update(joint=[0,0,0]),'axis'),
    (lambda p:p['rig']['origins'].update(joint=[0,float('inf'),0]),'origin'),
    (lambda p:p['rig']['scales'].update(joint=0),'scale'),
    (lambda p:p['parts'][0].update(vertexCount=100),'vertex bounds'),
    (lambda p:p['buffers']['positions'].update(byteOffset=1),'buffer bounds'),
    (lambda p:p.update(sha256='0'*64),'hash'),
])
def test_malformed_pack_rejected(tmp_path,change,message):
    data=fixture_pack(tmp_path);change(data)
    (tmp_path/'model.json').write_text(json.dumps(data))
    with pytest.raises(ValueError,match=message):
        adapter.make_model(tmp_path,{'massesKg':{'torso':.1,'joint':.02}})


def test_missing_scale_is_restored_and_bind_hierarchy_is_preserved(tmp_path):
    data=fixture_pack(tmp_path);data['rig'].pop('scales')
    (tmp_path/'model.json').write_text(json.dumps(data))
    model,_,info,_,_=adapter.make_model(tmp_path,{'massesKg':{'torso':.1,'joint':.02}})
    assert info['rig']['scales']=={'joint':1}
    assert info['restoredUnitScales']==['joint']
    d=mujoco.MjData(model);mujoco.mj_forward(model,d)
    np.testing.assert_allclose(d.body('joint').xpos-d.body('torso').xpos,[.02,0,0],atol=1e-14)
    # Robot proxies can touch the floor but cannot touch one another.
    assert model.geom('contact_joint').contype[0]==1
    assert model.geom('contact_joint').conaffinity[0]==2
    assert model.geom('floor').contype[0]==2
    assert model.geom('floor').conaffinity[0]==1


def test_com_override_is_used_in_body_local_mm(tmp_path):
    fixture_pack(tmp_path)
    model,_,info,_,_=adapter.make_model(tmp_path,{
        'massesKg':{'torso':.1,'joint':.02},'comMm':{'torso':[1,2,3]}})
    np.testing.assert_allclose(model.body('torso').ipos,[.001,.002,.003],atol=1e-14)
    assert info['massProperties']['torso']['basis']=='explicit-COM/box-inertia'


def test_negative_scale_drives_negative_angle(tmp_path):
    data=fixture_pack(tmp_path);data['rig']['scales']['joint']=-1
    (tmp_path/'model.json').write_text(json.dumps(data))
    model,xml,_,envelope,pack=adapter.make_model(tmp_path,{'massesKg':{'torso':.1,'joint':.02}})
    result=adapter.validate_stand(mujoco.MjModel.from_xml_string(xml),envelope,pack,.4)
    assert result['targetRad']==pytest.approx([-np.pi/2])
    assert result['finalQpos'][-1]<-.01
    assert result['maxContacts']>0
    with pytest.raises(ValueError,match='Duration'):
        adapter.validate_stand(model,envelope,pack,0)


def test_reference_mass_record_cannot_silently_drift(tmp_path):
    fixture_pack(tmp_path)
    with pytest.raises(ValueError,match='mass record hash'):
        adapter.make_model(tmp_path,{'massesKg':{'torso':.1,'joint':.02},
            'referenceMassRecord':{'path':'manifest/robot.yaml','sha256':'bad'}})
