// Reduced-order vented cup, not 3D CFD. All evolving fluid state stays on GPU.
// Coordinates: 50 mm/unit; y vertical, centered on the CAD cup.
struct Frame { gravity:vec4f, camera:vec4f, size:vec4f, control:vec4f, design:vec4f, tube:vec4f }
@group(0) @binding(0) var<uniform> f:Frame;
@group(0) @binding(1) var<storage,read_write> s:array<vec4f>;
@group(0) @binding(2) var<storage,read> path:array<vec4f>;
@group(0) @binding(3) var<storage,read_write> levels:array<f32>;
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
  return dot(s[3],vec4f(sin(p.x*4.5),sin(p.z*4.5),sin(p.x*11.),sin(p.z*11.)));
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
    if(f.control.w>.5){s[1].y=f.tube.w;s[1].x-=area*f.tube.w;}
    s[0]=vec4f(g,levelAt(s[1].x,g.y));
  }
  s[2].y+=f.control.y;
  s[4]+=f.control.y*vec4f(.12,-.04,.07,.035);
  var discharged=0.;
  let steps=u32(f.control.x);
  for(var step=0u;step<steps;step++){
    let dt=.002;
    let r=(f.design.x+f.design.y)*.5-f.design.w;
    let k=1.841/r;
    let omega=sqrt(196.2*acceleration*k*tanh(k*max(0.,s[1].x)/(3.14159265*r*r)));
    let error=atan2(sin(equilibrium-s[2].x),cos(equilibrium-s[2].x));
    let forcing=omega*omega*error;
    s[2].y+=(forcing-2.*.18*omega*s[2].y)*dt;
    s[2].x+=s[2].y*dt;
    s[2].w+=(omega*omega*(side-s[2].z)-2.*.18*omega*s[2].w)*dt;
    s[2].z+=s[2].w*dt;
    let normal=vec3f(-sin(s[2].x)*cos(s[2].z),cos(s[2].x)*cos(s[2].z),sin(s[2].z));
    let frequency=vec4f(29.,29.,60.,60.);
    s[4]+=(vec4f(forcing*.025,0,forcing*.008,0)-frequency*frequency*s[3]-frequency*.32*s[4])*dt;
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
    // One conserved inventory; no cosmetic refill, clamp, sleep or zeroing.
    s[1].x=max(0.,1.6-s[1].z-area*s[1].y);
    s[5].x+=dt;
  }
  s[1].w=discharged/max(.002,f32(steps)*.002);
  if(s[1].w>0.){s[5].y+=f32(steps)*.002;}else{s[5].y=0.;}
}
