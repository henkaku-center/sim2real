import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {experiment} from '../web/public/cup/flow.mjs';
import {surfaceWaves} from '../web/public/cup/waves.mjs';
import {phoneGravity,worldUp,viewPitch} from '../web/public/cup/gravity.mjs';

const design = JSON.parse(readFileSync(new URL('../web/public/cup/cup.json', import.meta.url)));
test('an impulse makes a curved surface, propagates across it, then damps out',()=>{
  const waves=surfaceWaves(design);
  const tick=()=>waves.update(1/120,62,[0,0,1],0,[0,0,1]);
  waves.kick(5);tick();
  const near=waves.at(15,-5,62),far=waves.at(-15,-5,62);
  assert.ok(near-far>1);
  assert.ok(Math.abs(near+far-2*waves.at(0,-5,62))>1); // impossible for a plane
  let excursion=0;
  for(let i=0;i<600;i++){
    tick();excursion=Math.max(excursion,Math.abs(waves.at(-15,-5,62)-far));
  }
  assert.ok(excursion>.5);
  assert.ok(Math.abs(waves.at(15,-5,62))<.1);
});
function hold(degrees, primed, dt = .002) {
  const simulation = experiment(design, 200, primed);
  let result;
  for (let i = 0; i < Math.round(4 / dt); i++) {
    result = simulation.step(degrees, dt);
    assert.ok(Math.abs(result.bulk + result.tube + result.lost - 200) < 1e-7);
  }
  return result;
}
test('sideways dry fold stops the column; filled tube discharges', () => {
  const dry = hold(90, false);
  assert.equal(dry.lost, 0);
  assert.ok(dry.front > 0 && dry.front < dry.length);
  const full = hold(90, true);
  assert.ok(full.lost > 25 && full.lost < 27);
  assert.ok(Math.abs(full.lost - hold(90, true, .001).lost) < .05);
});
test('upright equilibrates without discharge from either initial condition', () => {
  for (const primed of [false, true]) {
    const result = hold(0, primed);
    assert.equal(result.lost, 0);
    assert.ok(Math.abs(result.level - 62) < 1);
  }
});

test('three-axis phone gravity survives display rotation and camera orbit',()=>{
  const yaw=.7;
  const portrait=worldUp([0,1,0],0,yaw),landscape=worldUp([1,0,0],90,yaw);
  portrait.forEach((x,i)=>assert.ok(Math.abs(x-landscape[i])<1e-10));
  assert.ok(Math.abs(portrait[2]-Math.cos(viewPitch))<1e-10);
  for(const up of [portrait,worldUp([0,0,1],0,yaw),worldUp([1,0,0],0,yaw)]){
    const sim=experiment(design,200,false);
    let state;
    for(let i=0;i<2000;i++)state=sim.step(0,.002,up);
    up.forEach((x,i)=>assert.ok(Math.abs(x-state.normal[i])<.001));
    assert.ok(Math.abs(state.lost+state.bulk+state.tube-200)<1e-7);
  }
});

test('ungated orientation works while motion still needs a gesture', t=>{
  const browser=new EventTarget();
  let prompts=0;
  browser.DeviceMotionEvent={requestPermission(){prompts++;}};
  browser.DeviceOrientationEvent={};
  globalThis.window=browser;
  t.after(()=>{delete globalThis.window;});
  const canvas=new EventTarget();
  canvas.dataset={};
  phoneGravity(canvas);
  browser.dispatchEvent(Object.assign(new Event('deviceorientation'),{beta:35,gamma:5}));
  assert.equal(canvas.dataset.sensor,'orientation');
  assert.equal(prompts,0);
});

test('a tilt step excites slosh that overshoots and settles at fixed cup angle', () => {
  const sim=experiment(design,200,false);
  sim.step(0,0);
  const target=Math.PI/6;
  let peak=0, state=sim.step(30,.002);
  assert.ok(state.surfaceAngle < target/10);
  for(let i=0;i<2000;i++) {
    state=sim.step(30,.002);
    peak=Math.max(peak,state.surfaceAngle);
  }
  assert.ok(peak>target+.1);
  assert.ok(Math.abs(state.surfaceAngle-target)<.001);
  sim.kick();
  assert.ok(sim.step(30,.002).surfaceAngle>state.surfaceAngle+.005);
  assert.ok(Math.abs(state.bulk+state.tube+state.lost-200)<1e-7);
});
