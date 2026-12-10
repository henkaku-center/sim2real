import {phoneGravity,worldUp} from '../gravity.mjs';

// Input conditioning only: units are g, times ms. No liquid state lives here.
// Preserve squared high-frequency acceleration between draws: opposite pushes
// can cancel their mean force, but must not erase the energy of a shake.
export function accelerationWindow(){
  let samples=[],slow=[0,0,0],last=-Infinity;
  return {
    clear(){samples=[];slow=[0,0,0];last=-Infinity;},
    add(at,linear){
      if(!Number.isFinite(at)||linear?.length!==3||!linear.every(Number.isFinite)||at<=last)return false;
      const dt=Number.isFinite(last)?Math.min(.1,(at-last)/1000):1/60;
      const a=linear.map(x=>Math.max(-6,Math.min(6,x)));
      slow=slow.map((x,i)=>x+(a[i]-x)*(1-Math.exp(-dt/.25)));
      samples.push({at,a,high:a.map((x,i)=>x-slow[i])});last=at;
      if(samples.length>256)samples.shift();
      return true;
    },
    read(now,seconds,transform=x=>x){
      const dt=Math.max(.001,Math.min(.25,seconds)),start=now-dt*1000;
      const linear=[0,0,0],energy=[0,0,0];
      let covered=0;
      for(let i=0;i<samples.length;i++){
        const p=samples[i];
        // Missing events expire; do not keep driving foam after permission loss.
        const end=Math.min(now,p.at+100,samples[i+1]?.at??Infinity);
        const weight=Math.max(0,end-Math.max(start,p.at))/(dt*1000);
        if(!weight)continue;
        const a=transform(p.a),h=transform(p.high);
        for(let j=0;j<3;j++){linear[j]+=a[j]*weight;energy[j]+=h[j]*h[j]*weight;}
        covered+=weight;
      }
      samples=samples.filter(p=>p.at>=now-500);
      return {linear,energy,rms:Math.sqrt(energy.reduce((a,b)=>a+b,0)),covered,last};
    }
  };
}

export function cupMotion(canvas){
  // Reuse the existing gesture/permission and tilt-only fallback, unchanged.
  const fallback=phoneGravity(canvas),windowed=accelerationWindow();
  const apple=/iPad|iPhone|iPod/.test(navigator.userAgent)||
    (navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);
  const sign=apple?-1:1,axes=['x','y','z'];
  let vertical=null,lastGravity=-Infinity,lastSample=-Infinity,lastOrientation=-Infinity;
  const timestamp=e=>e.timeStamp>1e12?e.timeStamp-performance.timeOrigin:e.timeStamp;
  window.addEventListener('deviceorientation',event=>{
    if(Number.isFinite(event.beta)&&Number.isFinite(event.gamma))lastOrientation=timestamp(event);
  });
  canvas.dataset.shakeSensor=typeof window.DeviceMotionEvent==='undefined'
    ?'linear-acceleration-unavailable':'waiting-for-linear-acceleration';
  window.addEventListener('devicemotion',event=>{
    if(!axes.every(axis=>Number.isFinite(event.acceleration?.[axis]))){
      vertical=null;canvas.dataset.shakeSensor='linear-acceleration-unavailable';return;
    }
    const at=timestamp(event);
    const linear=axes.map(axis=>sign*event.acceleration[axis]/9.80665);
    if(!windowed.add(at,linear))return;
    lastSample=at;canvas.dataset.shakeSensor='linear-acceleration';
    if(axes.every(axis=>Number.isFinite(event.accelerationIncludingGravity?.[axis]))){
      const g=axes.map(axis=>sign*(event.accelerationIncludingGravity[axis]-event.acceleration[axis]));
      const norm=Math.hypot(...g);
      if(norm>2&&norm<18){
        const blend=vertical?1-Math.exp(-Math.max(1,at-lastGravity)/75):1;
        const filtered=g.map((x,i)=>(vertical?.[i]??0)*(1-blend)+x/norm*blend);
        const n=Math.hypot(...filtered);
        vertical=n>.001?filtered.map(x=>x/n):g.map(x=>x/norm);
        lastGravity=at;
      }
    }
  });
  return {
    clear(){windowed.clear();},
    sample(yaw,tilt,seconds,now=performance.now()){
      const screenAngle=screen.orientation?.angle??window.orientation??0;
      const c=Math.cos(tilt),s=Math.sin(tilt);
      const local=([x,y,z])=>[x*c-z*s,x*s+z*c,y];
      const transform=v=>local(worldUp(v,screenAngle,yaw));
      const measured=windowed.read(now,seconds,transform);
      // With fused motion, gravity and translation are separate. The old helper
      // clamps pushes to 1g; do not add its push again or clip vigorous motion.
      // Gravity remains the last known pose when events stop. Only a newer
      // orientation/accelerometer source replaces it; never resurrect the
      // fallback helper's old translational shove as if it were gravity.
      const useFused=vertical && lastOrientation<lastGravity+500 && canvas.dataset.sensor!=='accelerometer';
      const base=useFused?transform(vertical):local(fallback(yaw));
      const up=base.map((g,i)=>g+measured.linear[i]);
      if(now-lastSample>500 && canvas.dataset.shakeSensor==='linear-acceleration')
        canvas.dataset.shakeSensor='linear-acceleration-stale';
      return {...measured,up};
    }
  };
}
