// Shared by the existing sim2real browser worker and the APS showcase worker.
import {SERVO_PROFILE} from './servo-profile.mjs?v=20261202-1';
export {SERVO_PROFILE};
const attr=s=>String(s).replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;');
const vector=a=>a.map(x=>Number(x).toPrecision(16)).join(' ');
export function servoEnvelope({voltage=SERVO_PROFILE.nominalVoltage,strength=1}={}){
  if(!Number.isFinite(voltage)||voltage<=0||!Number.isFinite(strength)||strength<=0)throw Error('Positive finite voltage and strength required');
  const referenceTorque=SERVO_PROFILE.stallTorque*strength;
  return {voltage,strength,referenceTorque,torqueLimit:referenceTorque*voltage/SERVO_PROFILE.nominalVoltage,
    noLoadSpeed:SERVO_PROFILE.noLoadSpeed*voltage/SERVO_PROFILE.nominalVoltage};
}
export function servoActuatorXml(name,range,options={}){
  const e=servoEnvelope(options),kp=options.kp??SERVO_PROFILE.kp;
  if(!Number.isFinite(kp)||kp<0)throw Error('Finite nonnegative position gain required');
  const gain=kp*SERVO_PROFILE.nominalVoltage/e.referenceTorque;
  return `<dcmotor name="${attr(name)}" joint="${attr(name)}" input="position" nominal="${vector([SERVO_PROFILE.nominalVoltage,e.referenceTorque,SERVO_PROFILE.noLoadSpeed])}" saturation="${e.torqueLimit} 0 0" controller="${gain} 0 0 0 0 ${e.voltage}" ctrlrange="${vector(range)}"/>`;
}
export function servoModelXml(xml,options={}){
  let count=0;
  xml=xml.replace(/<position\b([^>]*?)\/>/g,(_,attributes)=>{
    const a=Object.fromEntries([...attributes.matchAll(/(\w+)="([^"]*)"/g)].map(m=>[m[1],m[2]]));
    if(a.name!==a.joint||!a.ctrlrange)throw Error('Expected named unit-gear joint position actuator');
    count++;return servoActuatorXml(a.name,a.ctrlrange.trim().split(/\s+/).map(Number),options);
  });
  if(!count)throw Error('No existing position actuators to upgrade');
  xml=xml.replace(/<joint\b([^>]*?)\/>/g,(_,a)=>`<joint${a.replace(/\s+damping="[^"]*"/,'')} damping="${SERVO_PROFILE.jointDamping}"/>`);
  xml=xml.replace(/<option\b([^>]*?)\/>/,(_,a)=>`<option${a.replace(/\s+integrator="[^"]*"/,'')} integrator="implicitfast"/>`);
  return xml;
}
export function principalTensor(diagonal,q){
  const [w,x,y,z]=q,r=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
    [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]];
  const v=(i,j)=>r[i].reduce((s,_,k)=>s+r[i][k]*diagonal[k]*r[j][k],0);
  return [v(0,0),v(1,1),v(2,2),v(0,1),v(0,2),v(1,2)];
}
export function payloadInertia(base,payload,position=[0,0,.06]){
  if(!Number.isFinite(payload)||payload<0||position.length!==3||position.some(x=>!Number.isFinite(x)))throw Error('Invalid payload');
  const mass=base.mass+payload,center=base.center.map((v,i)=>(v*base.mass+payload*position[i])/mass),tensor=[...base.tensor];
  for(const [m,p]of [[base.mass,base.center],[payload,position]]){
    const d=p.map((v,i)=>v-center[i]);
    tensor[0]+=m*(d[1]**2+d[2]**2);tensor[1]+=m*(d[0]**2+d[2]**2);tensor[2]+=m*(d[0]**2+d[1]**2);
    tensor[3]-=m*d[0]*d[1];tensor[4]-=m*d[0]*d[2];tensor[5]-=m*d[1]*d[2];
  }
  return {mass,center,tensor};
}
export function payloadXml(xml,base,payload){
  if(payload===0)return xml;
  const b=payloadInertia(base,payload);
  const inertial=`<inertial mass="${b.mass}" pos="${vector(b.center)}" fullinertia="${vector(b.tensor)}"/>`;
  return xml.replace(/(<body\b[^>]*\bname="torso"[^>]*>)([\s\S]*?)(?=<body\b|<\/body>)/,
    (_,start,contents)=>start+inertial+contents.replace(/<inertial\b[^>]*\/>/,''));
}
export class ServoTelemetry{
  constructor(count,limit){this.limit=limit;this.blockedSeconds=Array(count).fill(0);this.effortSeconds=Array(count).fill(0);this.latest=null;}
  update(torque,errorRad,speedRad,dt){
    const error=errorRad.map(v=>v*180/Math.PI),speed=speedRad.map(v=>v*180/Math.PI),effort=torque.map(v=>Math.abs(v)/this.limit),r=SERVO_PROFILE.blocked;
    const blocked=effort.map((v,i)=>v>=r.minimum_effort_fraction&&Math.abs(error[i])>=r.minimum_error_deg&&Math.abs(speed[i])<=r.maximum_speed_deg_s);
    blocked.forEach((v,i)=>{this.blockedSeconds[i]+=v?dt:0;this.effortSeconds[i]+=effort[i]**2*dt;});
    this.latest={torqueNm:[...torque],limitNm:this.limit,errorDeg:error,speedDegS:speed,effortFraction:effort,blocked,
      blockedSeconds:[...this.blockedSeconds],effortSquaredSeconds:[...this.effortSeconds],temperaturePrediction:false};
    return this.latest;
  }
}
