import assert from 'node:assert/strict';
import test from 'node:test';
import {accelerationWindow,cupMotion} from '../web/public/cup/gpu/motion.mjs';
import {worldUp,viewPitch} from '../web/public/cup/gravity.mjs';

test('opposite acceleration samples retain shake energy when mean force cancels',()=>{
  const w=accelerationWindow();
  w.add(0,[2,0,0]);w.add(50,[-2,0,0]);
  const r=w.read(100,.1);
  assert.ok(Math.abs(r.linear[0])<1e-9);
  assert.ok(r.rms>1.7);
  assert.equal(r.energy[1]+r.energy[2],0);
});
test('zero/gentle linear acceleration is not vigorous shake; invalid data is not zero',()=>{
  const w=accelerationWindow();
  assert.equal(w.add(0,[null,0,0]),false);
  assert.equal(w.add(0,[NaN,0,0]),false);
  assert.equal(w.add(0,[0,0]),false);
  for(let i=0;i<120;i++)w.add(i*1000/60,[.1*Math.sin(i),.1*Math.cos(i),0]);
  assert.ok(w.read(2000,1/6).rms<.2);
  assert.equal(w.read(2300,.1).rms,0);
  w.clear();
  assert.equal(w.read(2300,.1).covered,0);
});
test('all three axes contribute, and screen/camera rotation preserves energy',()=>{
  for(let axis=0;axis<3;axis++){
    const w=accelerationWindow(),a=[0,0,0];a[axis]=2;w.add(0,a);
    const r=w.read(16, .016);
    assert.ok(r.energy[axis]>3);
    const rotated=w.read(16,.016,v=>worldUp(v,90,.7));
    assert.ok(Math.abs(r.rms-rotated.rms)<1e-10);
  }
});
test('a sustained force stops counting as shake, without removing its mean force',()=>{
  const w=accelerationWindow();
  for(let i=0;i<180;i++)w.add(i*1000/60,[2,0,0]);
  const r=w.read(3000,1/60);
  assert.ok(Math.abs(r.linear[0]-2)<1e-10);
  assert.ok(r.rms<.001);
});
test('sensor energy integrated at 6/60Hz is invariant to draw cadence',()=>{
  function run(hz){
    const w=accelerationWindow();let sum=0,frameEnd=1000/hz;
    for(let i=0;i<180;i++){
      const t=i/60;
      w.add(t*1000,[2*Math.sin(t*31),1.6*Math.cos(t*37),1.4*Math.sin(t*41)]);
      if((i+1)*1000/60+1e-8>=frameEnd){
        const r=w.read(frameEnd,1/hz);sum+=r.rms*r.rms/hz;frameEnd+=1000/hz;
      }
    }
    return sum;
  }
  assert.ok(Math.abs(run(6)-run(60))<1e-8);
});
test('an opposite gravity sample cannot normalize a zero filtered vector',t=>{
  const browser=new EventTarget(),canvas=new EventTarget();
  browser.DeviceMotionEvent={};browser.DeviceOrientationEvent={};
  canvas.dataset={};
  globalThis.window=browser;globalThis.screen={orientation:{angle:0}};
  t.after(()=>{delete globalThis.window;delete globalThis.screen;});
  const motion=cupMotion(canvas);
  function sample(at,sign){
    const e=Object.assign(new Event('devicemotion'),{
      acceleration:{x:0,y:0,z:0},
      accelerationIncludingGravity:{x:0,y:sign*9.80665*Math.cos(viewPitch),z:sign*9.80665*Math.sin(viewPitch)}
    });
    Object.defineProperty(e,'timeStamp',{value:at});browser.dispatchEvent(e);
  }
  sample(0,1);const at=75*Math.log(2);sample(at,-1);
  const r=motion.sample(0,0,.002,at+1);
  assert.ok(r.up.every(Number.isFinite));
  assert.ok(r.up[1]<-.99);
  assert.equal(r.rms,0);
});
