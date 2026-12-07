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
  let device=null,previousTime;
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
    const blend=device?1-Math.exp(-Math.max(1,event.timeStamp-previousTime)/75):1;
    previousTime=event.timeStamp;
    const filtered=v.map((n,i)=>(device?.[i]??0)*(1-blend)+blend*n/length);
    const norm=Math.hypot(...filtered);
    if(norm>.001)device=filtered.map(n=>n/norm);
  }
  const listen=()=>window.addEventListener('devicemotion',sample);
  if(typeof Motion?.requestPermission==='function'){
    canvas.addEventListener('click',async()=>{
      try{if(await Motion.requestPermission()==='granted')listen();}catch{/* Touch still works. */}
    },{once:true});
  }else if(Motion)listen();
  return yaw=>worldUp(device,screen.orientation?.angle??window.orientation??0,yaw);
}
