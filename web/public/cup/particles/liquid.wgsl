// Cup coordinates: y is vertical, 1 unit = 50 mm. Particle/grid pressure
// projection with trilinear mass transfer; all simulation state stays on GPU.
struct Frame { gravity:vec4f, camera:vec4f, size:vec4f, motion:vec4f }
@group(0) @binding(0) var<uniform> f:Frame;
@group(0) @binding(1) var<storage,read_write> pos:array<vec4f>;
@group(0) @binding(2) var<storage,read_write> predicted:array<vec4f>;
@group(0) @binding(3) var<storage,read_write> vel:array<vec4f>;
@group(0) @binding(4) var<storage,read_write> mass:array<atomic<u32>>;
struct Momentum {x:atomic<i32>,y:atomic<i32>,z:atomic<i32>}
@group(0) @binding(5) var<storage,read_write> momentum:array<Momentum>;
const H=.14;
const DT=.0166666667;
fn hash(c:vec3i)->u32{return u32(c.x+16*(c.y+16*c.z));}
fn hole(p:vec2f)->f32{
  return min(length(p-vec2f(0.,.27)),min(length(p-vec2f(-.26,-.23)),length(p-vec2f(.26,-.23))));
}
fn boundary(p0:vec3f,previous:vec3f)->vec3f{
  var p=p0;
  p.y=clamp(p.y,-.907,.913);
  let r=mix(.57,.79,clamp((p.y+.95)/1.9,0.,1.))-.038;
  let radial=length(p.xz);
  if(radial>r){p.x*=r/radial;p.z*=r/radial;}
  if(f.size.w>.5 && (abs(p.x)<.061 || p.x*previous.x<0.)){
    var contact=p.zy;
    if(p.x*previous.x<0.){contact=mix(previous.zy,p.zy,previous.x/(previous.x-p.x));}
    if(hole(contact)>.107){p.x=select(-.061,.061,previous.x>=0.);}
  }
  return p;
}
@compute @workgroup_size(64) fn seed(@builtin(global_invocation_id) id:vec3u){
  let i=id.x;if(i>=arrayLength(&pos)){return;}
  let layer=i/136u;let slot=i%136u;
  let y=-.89+f32(layer)*.101;
  let r=(.536+(y+.89)*.116)*sqrt((f32(slot)+.5)/136.);
  let a=f32(slot)*2.399963+f32(layer)*.83;
  let p=vec3f(r*cos(a),y,r*sin(a));
  pos[i]=vec4f(boundary(p,p),1.);predicted[i]=pos[i];vel[i]=vec4f(0.);
}
@compute @workgroup_size(64) fn clear(@builtin(global_invocation_id) id:vec3u){
  if(id.x<arrayLength(&mass)){
    atomicStore(&mass[id.x],0u);
    atomicStore(&momentum[id.x].x,0);atomicStore(&momentum[id.x].y,0);atomicStore(&momentum[id.x].z,0);
  }
}
@compute @workgroup_size(64) fn scatter(@builtin(global_invocation_id) id:vec3u){
  let i=id.x;if(i>=arrayLength(&pos)){return;}
  let p=pos[i].xyz;
  let spin=vec3f(-p.y,p.x,0.)*f.motion.x;
  let u=vel[i].xyz*.99+(f.gravity.xyz+spin)*DT;
  let q=boundary(p+u*DT,p);predicted[i]=vec4f(q,1.);
  let grid=q/H+vec3f(7.5);let base=vec3i(floor(grid));let frac=fract(grid);
  for(var k=0;k<8;k++){
    let corner=vec3i(k&1,(k>>1)&1,(k>>2)&1);
    let weights=mix(1.-frac,frac,vec3f(corner));
    let node=hash(base+corner);let weight=round(4096.*weights.x*weights.y*weights.z);
    atomicAdd(&mass[node],u32(weight));
    let mv=vec3i(round(weight*u));
    atomicAdd(&momentum[node].x,mv.x);atomicAdd(&momentum[node].y,mv.y);atomicAdd(&momentum[node].z,mv.z);
  }
}
@compute @workgroup_size(64) fn apply(@builtin(global_invocation_id) id:vec3u){
  let i=id.x;if(i>=arrayLength(&pos)){return;}
  let q=predicted[i].xyz;let grid=q/H+vec3f(7.5);let base=vec3i(floor(grid));let frac=fract(grid);
  var correction=vec3f(0.);var average=vec3f(0.);
  for(var k=0;k<8;k++){
    let corner=vec3i(k&1,(k>>1)&1,(k>>2)&1);let signs=vec3f(corner)*2.-1.;
    let w=mix(1.-frac,frac,vec3f(corner));
    let node=hash(base+corner);let m=f32(atomicLoad(&mass[node]));
    let density=m/4096.;
    let mv=vec3f(f32(atomicLoad(&momentum[node].x)),f32(atomicLoad(&momentum[node].y)),f32(atomicLoad(&momentum[node].z)));
    average+=w.x*w.y*w.z*mv/max(1.,m);
    let excess=clamp(density/3.0-1.,0.,2.);
    correction-=signs*vec3f(w.y*w.z,w.x*w.z,w.x*w.y)*excess*.045;
  }
  let p=pos[i].xyz;let end=boundary(q+correction,p);
  let u=mix((end-p)/DT,average,.09);
  vel[i]=vec4f(u*min(1.,6./max(length(u),.001)),0.);
  pos[i]=vec4f(end,1.);
}
