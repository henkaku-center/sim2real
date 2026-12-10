// Reduced-order vented cup, not 3D CFD. All evolving fluid state stays on GPU.
// Coordinates: 50 mm/unit; y vertical, centered on the CAD cup.
struct Frame { gravity:vec4f, camera:vec4f, size:vec4f, control:vec4f, design:vec4f, tube:vec4f, linear:vec4f, shake:vec4f }
struct Drop { position:vec4f, velocity:vec4f }
@group(0) @binding(0) var<uniform> f:Frame;
@group(0) @binding(1) var<storage,read_write> s:array<vec4f>;
@group(0) @binding(2) var<storage,read> path:array<vec4f>;
@group(0) @binding(3) var<storage,read_write> levels:array<f32>;
@group(0) @binding(4) var<storage,read_write> drops:array<Drop>;
fn radius(y:f32)->f32 {return mix(f.design.x,f.design.y,(y+f.design.z*.5)/f.design.z)-f.design.w;}
fn volume(level:f32,n:vec3f)->f32 {
  var total=0.;let dz=(f.design.z-f.design.w)/48.;
  let radial=length(n.xz);
  for(var i=0;i<48;i++){
    let y=-f.design.z*.5+f.design.w+(f32(i)+.5)*dz;
    let r=radius(y);let span=radial*r;let h=level-y*n.y;
    if(h>=span){total+=3.14159265*r*r*dz;}
    else if(h> -span){let u=clamp(h/span,-1.,1.);total+=r*r*dz*(acos(-u)+u*sqrt(max(0.,1.-u*u)));}
  }
  return total;
}
fn wave(p:vec3f)->f32 {
  return dot(s[3],vec4f(sin(p.x*4.5),sin(p.z*4.5),sin(p.x*11.),sin(p.z*11.)))+
    s[8].z*.045*sin(p.x*25.+s[8].x)*sin(p.z*23.+s[8].y);
}
fn random(seed:f32)->f32{return fract(sin(seed*127.1+31.7)*43758.5453);}
// Reduced-order whitewater: airborne water is debited from the reservoir and
// returned on impact. The original lid contains spray; this is not rim leakage.
fn sprayStep(dt:f32){
  let n=s[0].xyz;
  var airborne=0.;
  if(s[6].z>0.){
    for(var i=0u;i<64u;i++){
      var d=drops[i];
      if(d.position.w<=0.){continue;}
      d.velocity=vec4f(d.velocity.xyz-196.2*f.gravity.xyz*dt,d.velocity.w+dt);
      d.position=vec4f(d.position.xyz+d.velocity.xyz*dt,d.position.w);
      let top=f.design.z*.5-.035;let bottom=-f.design.z*.5+f.design.w+.035;
      if(d.position.y>top){d.position.y=top;d.velocity.y=-abs(d.velocity.y)*.3;}
      if(d.position.y<bottom){d.position.y=bottom;d.velocity.y=abs(d.velocity.y)*.3;}
      let r=max(.01,radius(d.position.y)-.035);let distance=length(d.position.xz);
      if(distance>r){
        let normal=d.position.xz/max(.001,distance);
        d.position=vec4f(normal.x*r,d.position.y,normal.y*r,d.position.w);
        let velocity=d.velocity.xz-normal*max(0.,dot(d.velocity.xz,normal))*1.3;
        d.velocity=vec4f(velocity.x,d.velocity.y,velocity.y,d.velocity.w);
      }
      if(d.velocity.w>.018 && dot(d.position.xyz,n)-s[0].w-wave(d.position.xyz)<=.012){
        s[6].y=min(1.,s[6].y+d.position.w*12.);
        s[7].y+=1.;d.position.w=0.;
      }
      // A bounded parcel lifetime returns unresolved wall films to bulk rather
      // than deleting water or retaining inaccessible particles indefinitely.
      if(d.position.w>0. && d.velocity.w>2.){s[7].y+=1.;d.position.w=0.;}
      airborne+=d.position.w;drops[i]=d;
    }
  }
  s[6].w=min(2.,s[6].w+160.*s[8].z*dt);
  if(s[6].w>=1. && s[1].x>.02){
    s[6].w-=1.;
    for(var i=0u;i<64u;i++){
      if(drops[i].position.w>0.){continue;}
      let sequence=s[7].x+1.;var point=vec3f(0);var found=false;
      let a=normalize(cross(n,select(vec3f(1,0,0),vec3f(0,0,1),abs(n.x)>.8)));
      let b=cross(n,a);
      for(var attempt=0;attempt<8;attempt++){
        let key=sequence*9.+f32(attempt)*3.1;
        point=n*s[0].w+a*(random(key)*2.-1.)*1.05+b*(random(key+1.)*2.-1.)*1.05;
        point+=n*(wave(point)+.045);
        if(abs(point.y)<f.design.z*.5-.07 && length(point.xz)<radius(point.y)-.06){found=true;break;}
      }
      s[7].x=sequence;
      if(found){
        let volume=.00006+.00012*random(sequence+4.);
        let tangent=a*(random(sequence+6.)*2.-1.)+b*(random(sequence+8.)*2.-1.);
        drops[i]=Drop(vec4f(point,volume),vec4f(n*(6.+8.*s[8].z)+tangent*3.-f.linear.xyz*1.5,0.));
        airborne+=volume;s[7].z+=1.;
      }
      break;
    }
  }
  s[6].z=airborne;
}
// Geometry-only inversion computed once in parallel, never per-frame CPU work.
// Axial symmetry reduces the hydrostatic section to inclination × inventory.
@compute @workgroup_size(64) fn prepare(@builtin(global_invocation_id) id:vec3u){
  if(id.x>=65u*129u){return;}
  let inclination=f32(id.x/129u)*3.14159265/64.;
  let bulk=f32(id.x%129u)*1.6/128.;
  let normal=vec3f(sin(inclination),cos(inclination),0.);
  if(bulk==0.){
    let bottom=-f.design.z*.5+f.design.w;
    let top=f.design.z*.5;
    levels[id.x]=min(bottom*normal.y-radius(bottom)*abs(normal.x),top*normal.y-radius(top)*abs(normal.x));
    return;
  }
  var lo=-2.;var hi=2.;
  for(var j=0;j<17;j++){let mid=(lo+hi)*.5;if(volume(mid,normal)<bulk){lo=mid;}else{hi=mid;}}
  levels[id.x]=(lo+hi)*.5;
}
fn levelAt(bulk:f32,normalY:f32)->f32{
  let x=clamp(bulk/1.6*128.,0.,128.);
  let y=acos(clamp(normalY,-1.,1.))/3.14159265*64.;
  let ix=min(127u,u32(x));let iy=min(63u,u32(y));
  let a=mix(levels[iy*129u+ix],levels[iy*129u+ix+1u],x-f32(ix));
  let b=mix(levels[(iy+1u)*129u+ix],levels[(iy+1u)*129u+ix+1u],x-f32(ix));
  return mix(a,b,y-f32(iy));
}
@compute @workgroup_size(1) fn advance(){
  let area=3.14159265*f.tube.y*f.tube.y;
  let acceleration=length(f.gravity.xyz);
  // Effective gravity may briefly vanish during a shove; never normalize zero.
  let g=select(vec3f(0,1,0),f.gravity.xyz/max(acceleration,.0001),acceleration>.0001);
  let equilibrium=atan2(-g.x,g.y);
  let side=atan2(g.z,length(g.xy));
  if(f.control.z>.5){
    s[0]=vec4f(0,1,0,.29);s[1]=vec4f(1.6,0,0,0);
    s[2]=vec4f(equilibrium,0,side,0);s[3]=vec4f(0);s[4]=vec4f(0);s[5]=vec4f(0);
    s[6]=vec4f(0);s[7]=vec4f(0);s[8]=vec4f(0);
    for(var i=0u;i<64u;i++){drops[i]=Drop(vec4f(0),vec4f(0));}
    if(f.control.w>.5){s[1].y=f.tube.w;s[1].x-=area*f.tube.w;}
    s[0]=vec4f(g,levelAt(s[1].x,g.y));
  }
  s[2].y+=f.control.y;
  s[4]+=f.control.y*vec4f(.12,-.04,.07,.035);
  var discharged=0.;
  let steps=u32(f.control.x);
  for(var step=0u;step<steps;step++){
    let dt=.002;
    // Browser-fused linear acceleration, not tilt or a tap, supplies agitation.
    // Thresholds/lifetime are visual model parameters, not beverage calibration.
    let drive=smoothstep(.45,1.6,f.linear.w);
    s[6].x+=(drive-s[6].x)*(1.-exp(-8.*dt));
    s[8].z=smoothstep(.12,.8,s[6].x);
    s[6].y=clamp(s[6].y+(s[8].z*1.8*(1.-s[6].y)-.2*s[6].y)*dt,0.,1.);
    s[7].w=max(s[7].w,s[6].y);
    s[8].x+=dt*(s[2].y*.2+f.linear.x*.6);
    s[8].y+=dt*(s[2].w*.2+f.linear.z*.6);
    let r=(f.design.x+f.design.y)*.5-f.design.w;
    let k=1.841/r;
    let omega=sqrt(196.2*acceleration*k*tanh(k*max(0.,s[1].x)/(3.14159265*r*r)));
    let error=atan2(sin(equilibrium-s[2].x),cos(equilibrium-s[2].x));
    let forcing=omega*omega*error;
    s[2].y+=(forcing-2.*.18*omega*s[2].y)*dt;
    s[2].x+=s[2].y*dt;
    let sideForcing=omega*omega*(side-s[2].z);
    s[2].w+=(sideForcing-2.*.18*omega*s[2].w)*dt;
    s[2].z+=s[2].w*dt;
    let normal=vec3f(-sin(s[2].x)*cos(s[2].z),cos(s[2].x)*cos(s[2].z),sin(s[2].z));
    let frequency=vec4f(29.,29.,60.,60.);
    let agitation=s[6].x*min(vec4f(2.),vec4f(sqrt(f.shake.x+f.shake.y),sqrt(f.shake.z+f.shake.y),
      sqrt(f.shake.x+f.shake.y),sqrt(f.shake.z+f.shake.y)));
    let ripple=agitation*vec4f(sin(s[5].x*31.),cos(s[5].x*29.),sin(s[5].x*59.),cos(s[5].x*61.))*65.;
    s[4]+=(vec4f(forcing*.025,sideForcing*.025,forcing*.008,sideForcing*.008)+ripple-
      frequency*frequency*s[3]-frequency*.32*s[4])*dt;
    s[3]+=s[4]*dt;
    s[0]=vec4f(normal,levelAt(s[1].x,normal.y));
    var j=1u;
    while(j<u32(f.tube.z)-1u && path[j].w<s[1].y){j++;}
    let t=clamp((s[1].y-path[j-1u].w)/(path[j].w-path[j-1u].w),0.,1.);
    let front=mix(path[j-1u].xyz,path[j].xyz,t);
    let intake=s[0].w-dot(path[0].xyz,normal)+wave(path[0].xyz);
    if(intake<=0.){s[1].y=0.;}
    else{
      let head=intake*acceleration+dot(path[0].xyz-front,f.gravity.xyz);
      let speed=.5*sign(head)*sqrt(2.*196.2*abs(head));
      let next=max(0.,s[1].y+min(s[1].x/area,speed*dt));
      let exit=max(0.,next-f.tube.w)*area;
      s[1].z+=exit;discharged+=exit;
      s[1].y=min(f.tube.w,next);
    }
    sprayStep(dt);
    // Reservoir + tube + airborne water + discharged = initial 200 mL.
    // Foam is entrained-air coverage, not an additional reservoir of water.
    s[1].x=max(0.,1.6-s[1].z-area*s[1].y-s[6].z);
    s[5].x+=dt;
  }
  s[1].w=discharged/max(.002,f32(steps)*.002);
  if(s[1].w>0.){s[5].y+=f32(steps)*.002;}else{s[5].y=0.;}
}
