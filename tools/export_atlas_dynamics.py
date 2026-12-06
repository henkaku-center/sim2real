#!/usr/bin/env python3
"""Adapt an attributed render pack to the existing nominal MuJoCo servo model.

Masses are explicit scenario inputs, never inferred measurements. Optical faces
and flexible wires do not become contact hulls. This exporter sends no commands
to hardware and leaves the canonical reference designs unchanged.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import mujoco
import numpy as np
from sim.servo_load import default_envelope, load_profile, LoadMonitor
from sim.twin import load_spec


def sha(data):return hashlib.sha256(data).hexdigest()
def vec(values):return ' '.join(format(float(x),'.12g') for x in values)

def finite_vector(value, length, label):
    array=np.asarray(value,dtype=float)
    if array.shape!=(length,) or not np.isfinite(array).all():
        raise ValueError(f'{label} needs {length} finite coordinates')
    return array


def mass_properties(mass, bounds, center=None, tensor=None, contributions=None):
    """Scenario COM and inertia in SI; no geometry is treated as a measurement.

    Optional contributions explicitly partition the body mass. Each has massKg,
    comMm and sizeMm (uniform-box approximation), with parallel-axis composition.
    This prevents a light ornament from relocating all of a body's mass.
    """
    lo,hi=bounds
    size=np.maximum(hi-lo,.0005)
    com=(lo+hi)/2 if center is None else finite_vector(center,3,'COM')*.001
    inertia=np.diag(mass*(np.sum(size**2)-size**2)/12)
    if contributions is not None:
        if not contributions:raise ValueError('Mass contributions cannot be empty')
        masses=np.array([c['massKg'] for c in contributions],dtype=float)
        if not np.isfinite(masses).all() or np.any(masses<=0):
            raise ValueError('Mass contributions must be positive')
        if not math.isclose(float(masses.sum()),mass,rel_tol=1e-8,abs_tol=1e-12):
            raise ValueError('Mass contributions must sum to body mass')
        centers=np.array([finite_vector(c['comMm'],3,'Contribution COM')*.001 for c in contributions])
        sizes=np.array([finite_vector(c['sizeMm'],3,'Contribution size')*.001 for c in contributions])
        if np.any(sizes<=0):raise ValueError('Contribution sizes must be positive')
        com=np.average(centers,axis=0,weights=masses)
        inertia=np.zeros((3,3))
        for m,p,s in zip(masses,centers,sizes):
            delta=p-com
            inertia+=np.diag(m*(np.sum(s*s)-s*s)/12)
            inertia+=m*(delta@delta*np.eye(3)-np.outer(delta,delta))
        if center is not None:raise ValueError('Use contributions or COM override, not both')
    if tensor is not None:
        if contributions is not None:raise ValueError('Use contributions or inertia override, not both')
        xx,yy,zz,xy,xz,yz=finite_vector(tensor,6,'Inertia tensor')
        inertia=np.array([[xx,xy,xz],[xy,yy,yz],[xz,yz,zz]])
    eigenvalues=np.linalg.eigvalsh(inertia)
    if eigenvalues[0]<=0 or eigenvalues[2]>eigenvalues[0]+eigenvalues[1]+1e-14:
        raise ValueError('Inertia must be positive definite and satisfy triangle inequality')
    return com,[inertia[0,0],inertia[1,1],inertia[2,2],inertia[0,1],inertia[0,2],inertia[1,2]]


def make_model(pack_dir: Path, parameters: dict):
    manifest_bytes=(pack_dir/'model.json').read_bytes()
    manifest=json.loads(manifest_bytes)
    raw=(pack_dir/'model.bin').read_bytes()
    if sha(raw)!=manifest['sha256']:raise ValueError('Render pack hash mismatch')
    if manifest.get('schema')!='sesame-render-pack/1':raise ValueError('Unsupported render schema')
    if manifest.get('units')!='mm':raise ValueError('Expected millimetre render pack')
    r=manifest['rig'];names=r['names'];parents=r['parents']
    if len(set(names))!=len(names) or len(parents)!=len(names):raise ValueError('Invalid body IDs')
    if not names or any(not isinstance(n,str) or not n or n=='world' for n in names):
        raise ValueError('Invalid body names')
    if any(type(p) is not int or p < -1 or p>=len(names) for p in parents):
        raise ValueError('Invalid body parent')
    if [names[i] for i,p in enumerate(parents) if p==-1]!=['torso']:
        raise ValueError('Expected one torso root')
    for i in range(len(names)):
        seen=set();j=i
        while j!=-1:
            if j in seen:raise ValueError('Cyclic body hierarchy')
            seen.add(j);j=parents[j]
    for n in names:finite_vector(r['origins'].get(n),3,'Body origin')
    masses=parameters['massesKg']
    if set(masses)!=set(names):raise ValueError('Every body needs an explicit scenario mass')
    if any(isinstance(v,bool) or not math.isfinite(v) or v<=0 for v in masses.values()):raise ValueError('Masses must be finite and positive')
    fixed=set(parameters.get('fixedBodies',[]))
    if not fixed.issubset(names):raise ValueError('Unknown fixed body')
    if 'torso' in fixed:raise ValueError('Free root cannot be fixed')
    active=[n for i,n in enumerate(names) if parents[i]>=0 and n not in fixed]
    if any(n not in r['axes'] for n in active):raise ValueError('Active joint needs an axis')
    restored_scales=[]
    r.setdefault('scales',{})
    for n in active:
        axis=finite_vector(r['axes'][n],3,'Joint axis')
        if np.linalg.norm(axis)<1e-10:raise ValueError('Joint axis must be nonzero')
        if n not in r['scales']:r['scales'][n]=1;restored_scales.append(n)
        scale=r['scales'][n]
        if isinstance(scale,bool) or not math.isfinite(scale) or scale==0:
            raise ValueError('Joint scale must be finite and nonzero')
        for values in [manifest.get('defaultDegrees',{}),r.get('neutral',{})]:
            if not math.isfinite(values.get(n,90)):raise ValueError('Nonfinite joint target')
    for key in ['comMm','inertiaKgM2','massContributions','jointLimitsRad']:
        if not set(parameters.get(key,{})).issubset(names):raise ValueError(f'Unknown body in {key}')
    layout=manifest['buffers']['positions']
    if (type(layout['length']) is not int or type(layout['byteOffset']) is not int
        or layout['length']<=0 or layout['length']%3 or layout['byteOffset']<0
        or layout['byteOffset']%4 or layout['byteOffset']+4*layout['length']>len(raw)):
        raise ValueError('Invalid position buffer bounds')
    positions=np.frombuffer(raw,dtype='<f4',count=layout['length'],offset=layout['byteOffset']).reshape(-1,3)
    points={n:[] for n in names}
    for p in manifest['parts']:
        if p['body'] not in points:raise ValueError('Unbound mesh')
        start,count=p['vertexStart'],p['vertexCount']
        if type(start) is not int or type(count) is not int or start<0 or count<=0 or start+count>len(positions):
            raise ValueError('Invalid part vertex bounds')
        if p.get('unlit') or p['kind'] in ['sim-wire','sim-face']:continue
        points[p['body']].append(positions[p['vertexStart']:p['vertexStart']+p['vertexCount']]*.001)
    if any(not p for p in points.values()):raise ValueError('Every rigid body needs geometry')
    points={n:np.concatenate(v) for n,v in points.items()}
    if any(not np.isfinite(v).all() for v in points.values()):raise ValueError('Nonfinite geometry')
    bounds={n:[v.min(axis=0),v.max(axis=0)] for n,v in points.items()}
    reference=load_spec();profile=load_profile()
    envelope=default_envelope(parameters.get('voltage'),parameters.get('strength',1.0))
    dt=reference['simulation']['timestep_s']
    xml=ET.Element('mujoco',model='source-linked-atlas')
    ET.SubElement(xml,'compiler',angle='radian',autolimits='true',fusestatic='false')
    ET.SubElement(xml,'option',timestep=str(dt),integrator='implicitfast',gravity='0 0 -9.81')
    default=ET.SubElement(xml,'default')
    # Ground contacts only. A convex torso hull is not an interior clearance test.
    ET.SubElement(default,'geom',mass='0',friction=vec(reference['contact']['friction']),condim='3',contype='1',conaffinity='2')
    assets=ET.SubElement(xml,'asset')
    directions=np.array([d for d in itertools.product([-1,0,1],repeat=3) if any(d)],dtype=float)
    for i,n in enumerate(names):
        v=points[n];support=np.unique(v[np.argmax(v@directions.T,axis=0)],axis=0)
        if len(support)<4 or np.linalg.matrix_rank(support-support[0])<3:
            raise ValueError('Contact hull needs noncoplanar geometry')
        ET.SubElement(assets,'mesh',name=f'hull{i}',vertex=vec(support.ravel()),maxhullvert='32')
    world=ET.SubElement(xml,'worldbody')
    ET.SubElement(world,'geom',name='floor',type='plane',size='2 2 .01',contype='2',conaffinity='1')
    lowest=min(bounds[n][0][2]+r['origins'][n][2]*.001 for n in names)
    spawn=-lowest+reference['simulation']['spawn_clearance_mm']*.001
    visiting=set();created={}
    def body(i):
        if i in created:return created[i]
        if i in visiting:raise ValueError('Cyclic body hierarchy')
        visiting.add(i);n=names[i];parent=parents[i];origin=np.array(r['origins'][n])*.001
        if parent<0:
            if n!='torso':raise ValueError('Expected one torso root')
            node=ET.SubElement(world,'body',name=n,pos=vec(origin+[0,0,spawn]))
            ET.SubElement(node,'freejoint',name='root')
        else:
            if parent>=len(names):raise ValueError('Invalid body parent')
            node=ET.SubElement(body(parent),'body',name=n,pos=vec(origin-np.array(r['origins'][names[parent]])*.001))
            if n in active:
                limits=parameters.get('jointLimitsRad',{}).get(n,[-math.pi,math.pi])
                limits=finite_vector(limits,2,'Joint limits')
                if limits[0]>=limits[1]:raise ValueError('Joint limits must be increasing')
                ET.SubElement(node,'joint',name=n,type='hinge',axis=vec(r['axes'][n]),
                    range=vec(limits),damping=str(profile['mechanical_joint_damping_Nm_s_per_rad']))
        center,tensor=mass_properties(masses[n],bounds[n],parameters.get('comMm',{}).get(n),
            parameters.get('inertiaKgM2',{}).get(n),parameters.get('massContributions',{}).get(n))
        ET.SubElement(node,'inertial',mass=str(masses[n]),pos=vec(center),fullinertia=vec(tensor))
        ET.SubElement(node,'geom',name='contact_'+n,type='mesh',mesh=f'hull{i}')
        created[i]=node;visiting.remove(i);return node
    for i in range(len(names)):body(i)
    actuators=ET.SubElement(xml,'actuator')
    for n in active:ET.SubElement(actuators,'position',name=n,joint=n,kp=str(reference['actuator']['kp_Nm_per_rad']),
        forcerange=vec([-envelope.stall_torque_Nm,envelope.stall_torque_Nm]),forcelimited='true')
    spec=mujoco.MjSpec.from_string(ET.tostring(xml,encoding='unicode'))
    for actuator in spec.actuators:envelope.apply(actuator,reference['actuator']['kp_Nm_per_rad'])
    spec.compile()
    xml_text=spec.to_xml()
    # Metadata must describe the delivered artifact, including serializer
    # rounding, rather than the higher-precision pre-serialization spec.
    model=mujoco.MjModel.from_xml_string(xml_text)
    if model.nbody!=len(names)+1 or model.nu!=len(active):raise ValueError('Compiled body/joint count mismatch')
    source_files=['manifest/robot.yaml','manifest/twin.yaml','manifest/servo-load.yaml','sim/servo_load.py']
    mass_record=parameters.get('referenceMassRecord')
    if mass_record:
        record_path=(ROOT/mass_record['path']).resolve()
        if not record_path.is_relative_to(ROOT) or sha(record_path.read_bytes())!=mass_record['sha256']:
            raise ValueError('Reference mass record hash mismatch')
        source_files.append(mass_record['path'])
    info={'schema':'sesame-atlas-dynamics/1','engine':{'name':'MuJoCo','version':mujoco.__version__},
        'modelSha256':manifest['sha256'],'manifestSha256':sha(manifest_bytes),
        'generatorSha256':sha(Path(__file__).read_bytes()),
        'referenceSources':{p:sha((ROOT/p).read_bytes()) for p in source_files},
        'parameters':parameters,'bodyNames':names,'activeJoints':active,'fixedBodies':sorted(fixed),
        'restoredUnitScales':restored_scales,
        'massProperties':{n:{'massKg':float(model.body(n).mass[0]),
                            'comMm':(model.body(n).ipos*1000).tolist(),
                            'principalInertiaKgM2':model.body(n).inertia.tolist(),
                            'principalQuaternion':model.body(n).iquat.tolist(),
                            'basis':'mass-contributions' if n in parameters.get('massContributions',{}) else
                                    'explicit-COM/box-inertia' if n in parameters.get('comMm',{}) else 'uniform-box',
                            'inertiaOverride':n in parameters.get('inertiaKgM2',{})} for n in names},
        'referenceServo':{'voltage':envelope.supply_voltage_v,'stallTorqueNm':envelope.stall_torque_Nm,
                         'noLoadSpeedRadS':envelope.no_load_speed_rad_s},
        'scope':'Nominal scenario, not measured as-built dynamics. Explicit masses; uniform-box inertia unless corrected; 26-direction sampled convex ground-contact proxies, not conservative clearance envelopes; self contact and cable dynamics not modeled.',
        'rig':r,'xml':'physics.xml'}
    return model,xml_text,info,envelope,manifest


def validate_stand(model,envelope,manifest,seconds=4):
    if not math.isfinite(seconds) or seconds<model.opt.timestep:raise ValueError('Duration needs at least one timestep')
    data=mujoco.MjData(model);monitor=LoadMonitor(model,envelope);mujoco.mj_forward(model,data)
    names=[mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_ACTUATOR,i) for i in range(model.nu)]
    r=manifest['rig'];target=np.array([(manifest.get('defaultDegrees',{}).get(n,90)-r.get('neutral',{}).get(n,90))*math.pi/180*r.get('scales',{}).get(n,1) for n in names])
    max_torque=0.0;max_error=0.0;max_contacts=0
    for _ in range(round(seconds/model.opt.timestep)):
        t=min(1,data.time/2.2);data.ctrl[:]=target*t*t*(3-2*t)
        mujoco.mj_step(model,data);sample=monitor.update(data,model.opt.timestep)
        if any(not np.isfinite(v).all() for v in [data.qpos,data.qvel,data.qacc,data.actuator_force]):
            raise ValueError('Nonfinite nominal response')
        if any(w.number for w in data.warning):raise ValueError('MuJoCo warning during nominal response')
        max_torque=max(max_torque,float(np.abs(data.actuator_force).max(initial=0)))
        max_error=max(max_error,max(map(abs,sample['error_deg']),default=0))
        max_contacts=max(max_contacts,data.ncon)
    if max_torque>envelope.stall_torque_Nm*(1+1e-5):raise ValueError('Torque exceeds shared envelope')
    return {'seconds':float(data.time),'steps':round(seconds/model.opt.timestep),'finite':True,
        'warnings':0,'maxTorqueNm':max_torque,'maxTargetErrorDeg':max_error,
        'targetRad':target.tolist(),'maxContacts':max_contacts,
        'finalTargetErrorDeg':monitor.latest['error_deg'],'effortSquaredSeconds':monitor.latest['effort_squared_s'].copy(),
        'finalQpos':data.qpos.tolist(),'finalQvel':data.qvel.tolist(),
        'rootHeightM':float(data.qpos[2]),'scope':'Numerical smoke check, not a claim of standing success or physical validation'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('pack',type=Path);parser.add_argument('parameters',type=Path)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    model,xml,info,envelope,manifest=make_model(args.pack,json.loads(args.parameters.read_text()))
    # Test the serialized artifact, not just the in-memory builder.
    restored=mujoco.MjModel.from_xml_string(xml)
    if (restored.nbody!=len(info['bodyNames'])+1 or restored.nu!=len(info['activeJoints'])
        or {restored.body(i).name for i in range(1,restored.nbody)}!=set(info['bodyNames'])
        or [restored.actuator(i).name for i in range(restored.nu)]!=info['activeJoints']):
        raise ValueError('Serialized body/actuator identity mismatch')
    np.testing.assert_allclose(restored.actuator_forcerange,
        np.tile([-envelope.stall_torque_Nm,envelope.stall_torque_Nm],(restored.nu,1)),rtol=1e-6)
    if not restored.actuator_forcelimited.all():raise ValueError('Missing explicit actuator force limits')
    info['validation']=validate_stand(restored,envelope,manifest);info['xmlSha256']=sha(xml.encode())
    info['validation']['nativeXmlRoundtrip']=True
    args.output.mkdir(parents=True,exist_ok=True);(args.output/'physics.xml').write_text(xml)
    (args.output/'physics.json').write_text(json.dumps(info,separators=(',',':'),allow_nan=False))
    print(json.dumps({'model':args.pack.name,'bodies':model.nbody-1,'actuators':model.nu,'validation':info['validation']}))

if __name__=='__main__':main()
