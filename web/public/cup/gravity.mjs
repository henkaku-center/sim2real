export const viewPitch=.23;

// Invert the same camera transform used to draw the cup. Motion axes stay
// attached to the device's natural orientation when the page rotates.
export function worldUp(device,screenDegrees,yaw){
  if(!device)return [0,0,1];
  const [x,y,z]=device,a=screenDegrees*Math.PI/180;
  const right=x*Math.cos(a)-y*Math.sin(a),up=x*Math.sin(a)+y*Math.cos(a);
  const depth=z*Math.cos(viewPitch)-up*Math.sin(viewPitch);
  return [right*Math.cos(yaw)+depth*Math.sin(yaw),
    depth*Math.cos(yaw)-right*Math.sin(yaw),up*Math.cos(viewPitch)+z*Math.sin(viewPitch)];
}

export function phoneGravity(canvas){
  const Motion=window.DeviceMotionEvent;
  const Orientation=window.DeviceOrientationEvent;
  let device=null,previousTime,lastMotion=-Infinity,lastAccelerometer=-Infinity;
  let shove=null;
  // Apple's Core Motion reports gravitational acceleration; the W3C
  // accelerometer convention on Android reports the opposite (proper force).
  const apple=/iPad|iPhone|iPod/.test(navigator.userAgent)||
    (navigator.platform==='MacIntel' && navigator.maxTouchPoints>1);
  function sample(event){
    const total=event.accelerationIncludingGravity,linear=event.acceleration;
    if(!total)return;
    const axes=['x','y','z'];
    if(!axes.every(axis=>Number.isFinite(total[axis])))return;
    const fused=axes.every(axis=>Number.isFinite(linear?.[axis]));
    const v=axes.map(axis=>(apple?-1:1)*(total[axis]-(fused?linear[axis]:0)));
    const length=Math.hypot(...v);
    if(length<2 || length>18)return;
    lastMotion=performance.now();
    // A lateral shove changes apparent gravity even at a fixed phone angle.
    // Use measured linear acceleration only; never infer travel from tilt.
    shove=fused?axes.map(axis=>Math.max(-1,Math.min(1,(apple?-1:1)*linear[axis]/9.80665))):null;
    accept(v,length,lastMotion,'motion');
  }
  function accept(v,length,time,source){
    const blend=device?1-Math.exp(-Math.max(1,time-previousTime)/75):1;
    previousTime=time;
    const filtered=v.map((n,i)=>(device?.[i]??0)*(1-blend)+blend*n/length);
    const norm=Math.hypot(...filtered);
    if(norm>.001){
      device=filtered.map(n=>n/norm);
      if(canvas.dataset.sensor!==source)canvas.dataset.sensor=source;
    }
  }
  function orientation(e){
    const now=performance.now();
    if(now-Math.max(lastMotion,lastAccelerometer)<500 || !Number.isFinite(e.beta) || !Number.isFinite(e.gamma))return;
    const b=e.beta*Math.PI/180,g=e.gamma*Math.PI/180;
    accept([-Math.cos(b)*Math.sin(g),Math.sin(b),Math.cos(b)*Math.cos(g)],1,now,'orientation');
  }
  // An independently available source must not wait for the other API's gesture.
  const gated=new Map();
  for(const [api,name,handler] of [[Motion,'devicemotion',sample],[Orientation,'deviceorientation',orientation]]){
    const listen=()=>window.addEventListener(name,handler);
    if(typeof api?.requestPermission==='function')gated.set(api,listen);
    else listen();
  }
  let accelerometer;
  function startAccelerometer(){
    if(accelerometer || typeof window.Accelerometer!=='function')return;
    try{
      accelerometer=new window.Accelerometer({frequency:30});
      accelerometer.onreading=()=>{
        const v=[accelerometer.x,accelerometer.y,accelerometer.z];
        if(!v.every(Number.isFinite) || performance.now()-lastMotion<500)return;
        const length=Math.hypot(...v);
        if(length>2 && length<18){
          lastAccelerometer=performance.now();
          accept(v,length,lastAccelerometer,'accelerometer');
        }
      };
      accelerometer.onerror=()=>{accelerometer=null;};
      accelerometer.start();
    }catch{accelerometer=null;}
  }
  if(!gated.size)startAccelerometer();
  let pending=false,attemptTime=-Infinity;
  async function enable(){
    const now=performance.now();
    if(!gated.size){startAccelerometer();return;}
    if(pending || (device && Number.isFinite(attemptTime)) || now-attemptTime<250)return;
    attemptTime=now;
    pending=true;
    // Both calls must start inside the gesture, before either promise settles.
    const previousCount=gated.size;
    await Promise.allSettled(Array.from(gated,async ([api,listen])=>{
      if(await api.requestPermission()!=='granted')return;
      listen();gated.delete(api);startAccelerometer();
    }));
    pending=false;
    if(!device)canvas.dataset.sensor=gated.size<previousCount?'waiting':'permission-unavailable';
  }
  canvas.dataset.sensor=gated.size?'tap-to-enable':'waiting';
  // On a touch device a drag can end without ever generating a click.
  canvas.addEventListener('touchend',enable,{passive:true});
  canvas.addEventListener('pointerup',enable);
  canvas.addEventListener('click',enable);
  return yaw=>{
    let up=device;
    if(shove && device){
      const decay=Math.exp(-Math.max(0,performance.now()-lastMotion-30)/70);
      up=device.map((g,i)=>g+decay*shove[i]);
    }
    return worldUp(up,screen.orientation?.angle??window.orientation??0,yaw);
  };
}
