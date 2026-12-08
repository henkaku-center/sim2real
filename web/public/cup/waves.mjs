// Residual surface displacement, in mm, on a moving section through the cup.
// The bulk solver carries the long slosh mode. Here short gravity waves propagate
// between neighbouring cells and reflect at the cup boundary (zero normal flux).
export function surfaceWaves(d){
  const N=27,half=(N-1)/2,dx=Math.hypot(d.height/2,d.rimRadius)/(half-1);
  const wet=new Uint8Array(N*N);
  // Two representative phase speeds, c²=g/k+σk/ρ in mm units. This
  // approximates dispersion without an FFT. The bulk mode handles depth.
  const bands=[{wavelength:48,damping:.984},{wavelength:15,damping:.963}].map(b=>{
    const k=2*Math.PI/b.wavelength;
    return {...b,stiffness:(9810/k+72000*k)/(dx*dx),
      h:new Float32Array(N*N),v:new Float32Array(N*N)};
  });
  const center=d.height/2;
  let ux=1,uz=0,vx=0,vy=1,vz=0,carry=0,impulse=0,lastX,lastY,lastZ;
  const tick=1/120;
  function update(dt,level,n,theta,gravity){
    carry+=dt;
    if(carry+1e-9<tick)return;
    carry-=tick;
    ux=Math.cos(theta);uz=Math.sin(theta);
    vx=n[1]*uz;vy=n[2]*ux-n[0]*uz;vz=-n[1]*ux;
    const base=level-center*n[2];
    const [gx,gy,gz]=gravity;
    const dgx=gx-(lastX??gx),dgy=gy-(lastY??gy),dgz=gz-(lastZ??gz);
    lastX=gx;lastY=gy;lastZ=gz;
    const driveU=dgx*ux+dgz*uz,driveV=dgx*vx+dgy*vy+dgz*vz;
    let count=0;
    for(let j=1;j<N-1;j++)for(let i=1;i<N-1;i++){
      const k=j*N+i,u=(i-half)*dx,w=(j-half)*dx;
      const x=n[0]*base+ux*u+vx*w,y=n[1]*base+vy*w,z=center+n[2]*base+uz*u+vz*w;
      const r=d.baseRadius-d.wall+(d.rimRadius-d.baseRadius)*z/d.height;
      wet[k]=z>=d.wall && z<=d.height && x*x+y*y<r*r;
      if(!wet[k]){for(const {h,v} of bands)h[k]=v[k]=0;continue;}
      // Wall acceleration excites the edge more than the middle. Touch imparts
      // a localized impulse; afterwards propagation needs no animation clock.
      const edge=Math.min(1,(u*u+w*w)/(r*r));
      const forcing=-6*(driveU*u+driveV*w);
      bands[0].v[k]+=forcing*edge;
      bands[1].v[k]+=forcing*edge*(edge-.6);
      if(impulse){
        const dist2=(u-15)**2+(w+5)**2,broad=Math.exp(-dist2/160);
        bands[0].v[k]+=impulse*broad;
        bands[1].v[k]+=impulse*(Math.exp(-dist2/42)-.263*broad);
      }
      count++;
    }
    impulse=0;
    if(!count)return;
    for(const {h,v,stiffness,damping} of bands){
      let meanV=0,mean=0;
      for(let k=N+1;k<h.length-N-1;k++)if(wet[k]){
        const lap=wet[k-1]*(h[k-1]-h[k])+wet[k+1]*(h[k+1]-h[k])+
          wet[k-N]*(h[k-N]-h[k])+wet[k+N]*(h[k+N]-h[k]);
        v[k]=Math.max(-340,Math.min(340,(v[k]+tick*stiffness*lap)*damping));
        meanV+=v[k];
      }
      meanV/=count;
      for(let k=0;k<h.length;k++)if(wet[k]){
        v[k]-=meanV;
        h[k]=Math.max(-10,Math.min(10,h[k]+v[k]*tick));mean+=h[k];
      }
      mean/=count;
      for(let k=0;k<h.length;k++)if(wet[k])h[k]-=mean;
    }
  }
  function at(x,y,z){
    const a=(x*ux+(z-center)*uz)/dx+half,b=(x*vx+y*vy+(z-center)*vz)/dx+half;
    const i=Math.floor(a),j=Math.floor(b);
    if(i<0||i>=N-1||j<0||j>=N-1)return 0;
    const k=i+j*N,f=a-i,g=b-j;
    let value=0;
    for(const {h} of bands)value+=(h[k]*(1-f)+h[k+1]*f)*(1-g)+(h[k+N]*(1-f)+h[k+N+1]*f)*g;
    return value;
  }
  return {update,at,kick(strength){impulse=Math.max(-220,Math.min(220,impulse+strength*32));}};
}
