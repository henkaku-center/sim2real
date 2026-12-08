import {surfaceWaves} from './waves.mjs';
// Vented reservoir: bulk slosh plus a bounded, spatial surface-wave field.
// Lengths in mm, time in seconds, liquid inventories in mm³.
export function centerline(d) {
  const points = [d.start];
  for (const segment of d.segments) {
    const [a, b] = segment;
    const [x, z] = points.at(-1);
    if (!b) {
      const n = Math.ceil(Math.hypot(a[0]-x, a[1]-z));
      for (let i=1; i<=n; i++) points.push([x+(a[0]-x)*i/n, z+(a[1]-z)*i/n]);
      continue;
    }
    // Circle through start, midpoint and end.
    const u=a[0]-x, v=a[1]-z, w=b[0]-x, k=b[1]-z;
    const det=2*(u*k-v*w);
    const cx=((u*u+v*v)*k-(w*w+k*k)*v)/det;
    const cz=(u*(w*w+k*k)-w*(u*u+v*v))/det;
    const t0=Math.atan2(-cz,-cx);
    let dt=Math.atan2(k-cz,w-cx)-t0;
    if (dt*det<=0) dt+=Math.sign(det)*2*Math.PI;
    const r=Math.hypot(cx,cz), n=Math.ceil(Math.abs(dt)*r);
    for (let i=1; i<=n; i++) {
      const t=t0+dt*i/n;
      points.push([x+cx+r*Math.cos(t),z+cz+r*Math.sin(t)]);
    }
  }
  return points;
}

export function experiment(d, fillML, primed) {
  const path=centerline(d), lengths=[0], area=Math.PI*d.boreRadius**2;
  for (let i=1; i<path.length; i++)
    lengths.push(lengths[i-1]+Math.hypot(path[i][0]-path[i-1][0],path[i][1]-path[i-1][1]));
  const end=lengths.at(-1);
  let front=primed?end:0, bulk=fillML*1000-area*front, lost=0;
  const radius=(d.baseRadius+d.rimRadius)/2-d.wall, k=1.841/radius;
  let surfaceAngle, angularVelocity=0,sideAngle=0,sideVelocity=0;
  const waves=surfaceWaves(d);
  // Fundamental circular-cylinder mode (NASA SP-106); equivalent radius
  // and damping are estimates for the taper, not calibrated coefficients.
  function kick(impulse=5) {
    waves.kick(impulse);
    angularVelocity=Math.max(-16,Math.min(16,angularVelocity+impulse));
  }
  const dz=(d.height-d.wall)/120;
  const rings=Array.from({length:120},(_,i)=>{
    const z=d.wall+(i+.5)*dz;
    return [z,d.baseRadius+(d.rimRadius-d.baseRadius)*z/d.height-d.wall];
  });
  let level=0,levelNormalZ=NaN,levelVolume=NaN;
  function step(degrees,dt,worldUp=[0,0,1]) {
    const tilt=degrees*Math.PI/180,st=Math.sin(tilt),ct=Math.cos(tilt);
    const [wx,wy,wz]=worldUp;
    const nx=wx*ct-wz*st,nz=wx*st+wz*ct;
    const angle=Math.hypot(nx,nz)>1e-8?Math.atan2(-nx,nz):(surfaceAngle??0);
    surfaceAngle??=angle;
    const error=Math.atan2(Math.sin(angle-surfaceAngle),Math.cos(angle-surfaceAngle));
    const depth=bulk/(Math.PI*radius**2);
    const omega=Math.sqrt(9810*k*Math.tanh(k*depth));
    angularVelocity+=(omega*omega*error-2*.13*omega*angularVelocity)*dt;
    surfaceAngle+=angularVelocity*dt;
    const sideTarget=Math.atan2(wy,Math.hypot(nx,nz));
    sideVelocity+=(omega*omega*(sideTarget-sideAngle)-2*.13*omega*sideVelocity)*dt;
    sideAngle+=sideVelocity*dt;
    const flat=Math.cos(sideAngle);
    const normal=[-Math.sin(surfaceAngle)*flat,Math.sin(sideAngle),Math.cos(surfaceAngle)*flat];
    const radial=Math.hypot(normal[0],normal[1]);
    const height=([x,z])=>x*normal[0]+z*normal[2];
    const gravityHeight=([x,z])=>x*nx+z*nz;
    function below(level) {
      let vol=0;
      for (const [z,r] of rings) {
        const span=radial*r, h=level-z*normal[2];
        if (h>=span) vol+=Math.PI*r*r*dz;
        else if (h> -span) {
          const u=h/span;
          vol+=r*r*dz*(Math.acos(-u)+u*Math.sqrt(1-u*u));
        }
      }
      return vol;
    }
    // A round cup is azimuthally symmetric. Reuse the inversion while the
    // fill and inclination are unchanged to within the spatial discretization.
    if(!(Math.abs(normal[2]-levelNormalZ)<1e-7 && Math.abs(bulk-levelVolume)<1)){
      let lo=-160,hi=160;
      for(let i=0;i<20;i++) {
        const mid=(lo+hi)/2;
        if(below(mid)<bulk) lo=mid; else hi=mid;
      }
      level=(lo+hi)/2;levelNormalZ=normal[2];levelVolume=bulk;
    }
    const j=Math.max(1,lengths.findIndex(l=>l>=front));
    const f=(front-lengths[j-1])/(lengths[j]-lengths[j-1]);
    waves.update(dt,level,normal,surfaceAngle,[nx,wy,nz]);
    const intakeDepth=level-height(path[0])+waves.at(path[0][0],0,path[0][1]);
    const head=intakeDepth+gravityHeight(path[0])-
      (gravityHeight(path[j-1])*(1-f)+gravityHeight(path[j])*f);
    // A dry intake breaks the column. Residual liquid is assigned back to
    // the reservoir; individual droplets and air slugs are not resolved.
    if(dt>0 && intakeDepth<=0) { bulk+=front*area; front=0; }
    else if(dt>0) {
      const speed=.50*Math.sign(head)*Math.sqrt(2*9810*Math.abs(head));
      const next=Math.max(0,front+Math.min(bulk/area,speed*dt));
      bulk-=(next-front)*area;
      lost+=Math.max(0,next-end)*area;
      front=Math.min(end,next);
    }
    return {level,surfaceAngle,normal,waves,front,length:end,lost:lost/1000,bulk:bulk/1000,tube:front*area/1000};
  }
  return {step,path,kick};
}
