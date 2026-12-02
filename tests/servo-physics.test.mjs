import {test} from 'node:test';
import assert from 'node:assert/strict';
import {servoEnvelope,servoModelXml,payloadInertia,ServoTelemetry} from '../web/src/servo-physics.mjs';

test('default browser model uses canonical finite-voltage actuators, not unlimited poses',()=>{
  const xml='<mujoco><option timestep=".002"/><worldbody><body name="torso"><joint name="j" damping=".01"/></body></worldbody><actuator><position name="j" joint="j" kp=".6" ctrlrange="-1 1"/></actuator></mujoco>';
  const out=servoModelXml(xml,{voltage:2.4,strength:.5});
  assert.match(out,/<dcmotor/);assert.doesNotMatch(out,/<position\b/);
  assert.match(out,/integrator="implicitfast"/);assert.match(out,/damping="0"/);
  assert.equal(servoEnvelope({voltage:2.4,strength:.5}).torqueLimit,.044);
});
test('payload updates COM and parallel-axis inertia',()=>{
  const b=payloadInertia({mass:.3,center:[0,0,0],tensor:[.01,.02,.03,0,0,0]},.3,[0,0,.06]);
  assert.equal(b.mass,.6);assert.deepEqual(b.center,[0,0,.03]);
  assert.ok(Math.abs(b.tensor[0]-(.01+.00054))<1e-12);
  assert.ok(Math.abs(b.tensor[1]-(.02+.00054))<1e-12);assert.equal(b.tensor[2],.03);
});
test('stationary high effort accumulates a proxy without claiming temperature',()=>{
  const monitor=new ServoTelemetry(1,.176);
  for(let i=0;i<500;i++)monitor.update([.176],[1],[0],.002);
  assert.ok(Math.abs(monitor.latest.blockedSeconds[0]-1)<1e-10);
  assert.ok(Math.abs(monitor.latest.effortSquaredSeconds[0]-1)<1e-10);
  assert.equal(monitor.latest.temperaturePrediction,false);
  monitor.update([.176],[0],[0],.002);assert.equal(monitor.latest.blocked[0],false);
});
