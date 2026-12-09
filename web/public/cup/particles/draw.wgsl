struct Frame { gravity:vec4f, camera:vec4f, size:vec4f, motion:vec4f }
@group(0) @binding(0) var<uniform> f:Frame;
@group(0) @binding(1) var<storage,read> particles:array<vec4f>;
@group(0) @binding(2) var field:texture_2d<f32>;
@group(0) @binding(3) var linearSampler:sampler;
@group(0) @binding(4) var<storage,read> surface:array<vec4f>;
fn rotate2(p:vec2f,a:f32)->vec2f{return vec2f(cos(a)*p.x-sin(a)*p.y,sin(a)*p.x+cos(a)*p.y);}
fn camera(p0:vec3f)->vec3f{
  let t=rotate2(p0.xy,-f.camera.x);let s=rotate2(vec2f(t.x,p0.z),f.camera.y);
  let v=rotate2(vec2f(t.y,s.y),f.camera.z);return vec3f(s.x,v);
}
fn cup(p:vec3f)->vec3f{
  let v=rotate2(p.yz,-f.camera.z);let s=rotate2(vec2f(p.x,v.y),-f.camera.y);
  return vec3f(rotate2(vec2f(s.x,v.x),f.camera.x),s.y);
}
fn extent()->vec2f{return 1.35*max(vec2f(1.),f.size.xy/f.size.yx);}
struct Sprite{@builtin(position) clip:vec4f,@location(0) local:vec2f,@location(1) depth:f32}
const PATCH=1.32;
fn surfaceUV(p:vec3f)->vec2f{
  let n=surface[0].xyz;
  let a=normalize(cross(n,select(vec3f(1,0,0),vec3f(0,0,1),abs(n.x)>.8)));
  return vec2f(dot(p,a),dot(p,cross(n,a)))/PATCH;
}
@vertex fn splat(@builtin(vertex_index) k:u32,@builtin(instance_index) i:u32)->Sprite{
  let corner=array<vec2f,6>(vec2f(-1,-1),vec2f(1,-1),vec2f(-1,1),vec2f(-1,1),vec2f(1,-1),vec2f(1,1))[k];
  let p=particles[i].xyz;
  return Sprite(vec4f(surfaceUV(p)+corner*.22/PATCH,0.,1.),corner,dot(p,surface[0].xyz)-surface[0].w);
}
@fragment fn accumulate(s:Sprite)->@location(0) vec4f{
  let r=1.-dot(s.local,s.local);if(r<=0.){discard;}
  let w=r*r*r;
  // In a gravity-aligned atlas collect a smooth upper envelope, not visible
  // spheres. A bounded exponential favours samples nearest the free surface.
  let top=w*exp(6.*clamp(s.depth,-1.,.8));
  return vec4f(top,top*s.depth,w,0.);
}
@vertex fn screen(@builtin(vertex_index) k:u32)->@builtin(position) vec4f{
  let p=array<vec2f,3>(vec2f(-1,-1),vec2f(3,-1),vec2f(-1,3))[k];return vec4f(p,0.,1.);
}
fn signedHeight(p:vec3f)->f32{
  let base=dot(p,surface[0].xyz)-surface[0].w;
  if(f.motion.y<=0.){return base;}
  let uv=surfaceUV(p)*vec2f(.5,-.5)+.5;
  let m=textureSampleLevel(field,linearSampler,uv,0.).xyz;
  let wave=clamp(m.y/max(.001,m.x)+.15,-.5,.65)*smoothstep(.15,1.4,m.z);
  return base-wave*f.motion.y;
}
fn radialProfile(y:f32)->f32{return .6+.22*(y+.95)/1.9;}
// Ray against tapered cup shell: return near/far camera-ray distances.
fn intersect(ro:vec3f,rd:vec3f)->vec2f{
  let taper=.22/1.9;let r=radialProfile(ro.y);let v=taper*rd.y;
  let a=dot(rd.xz,rd.xz)-v*v;let b=dot(ro.xz,rd.xz)-r*v;let c=dot(ro.xz,ro.xz)-r*r;
  var lo=0.;var hi=8.;
  if(abs(rd.y)>.0001){
    let t0=(-.95-ro.y)/rd.y;let t1=(.95-ro.y)/rd.y;
    lo=max(lo,min(t0,t1));hi=min(hi,max(t0,t1));
  }else if(abs(ro.y)>.95){return vec2f(1.,0.);}
  if(lo>hi){return vec2f(1.,0.);}
  if(abs(a)<1e-5){
    if(abs(b)>.00001){if(b>0.){hi=min(hi,-c/(2.*b));}else{lo=max(lo,-c/(2.*b));}}
    else if(c>0.){return vec2f(1.,0.);}
  }else{
    let disc=b*b-a*c;
    if(disc<0. && a>0.){return vec2f(1.,0.);}
    if(disc>=0.){
      let root=sqrt(disc);let aa=(-b-root)/a;let bb=(-b+root)/a;
      if(a>0.){lo=max(lo,min(aa,bb));hi=min(hi,max(aa,bb));}
      // Cap clipping excludes the second nappe; only one exterior
      // interval of the quadratic can intersect the physical frustum.
      else if(lo<=min(aa,bb)){hi=min(hi,min(aa,bb));}else{lo=max(lo,max(aa,bb));}
    }
  }
  return vec2f(lo,hi);
}
@fragment fn shade(@builtin(position) frag:vec4f)->@location(0) vec4f{
  let uv=frag.xy/f.size.xy;let plane=(uv*vec2f(2,-2)+vec2f(-1,1))*extent();
  let ro=cup(vec3f(plane,3.));let rd=cup(vec3f(0,0,-1));
  let wall=intersect(ro,rd);
  var col=mix(vec3f(.969,.965,.921),vec3f(.855,.897,.856),min(1.,length(uv-.5)*1.25));
  let shadow=exp(-pow(plane.x/.66,2.)-pow((plane.y+1.17)/.09,2.));col*=1.-.075*shadow;
  if(wall.y>wall.x){
    let front=ro+rd*wall.x;
    let side=normalize(vec3f(front.x,-.116*radialProfile(front.y),front.z));
    let fres=pow(1.-clamp(abs(dot(side,rd)),0.,1.),3.);
    col=mix(col,vec3f(.35,.53,.48),.045+.3*fres);
    // The translucent web and its three ports are intersected independently
    // of the liquid field. Tint is reduced where there is liquid in front.
    if(f.size.w>.5 && abs(rd.x)>.001){
      let t=-ro.x/rd.x;let p=ro+t*rd;
      if(t>=wall.x && t<=wall.y){
        let hole=min(length(p.zy-vec2f(0,.27)),min(length(p.zy-vec2f(-.26,-.23)),length(p.zy-vec2f(.26,-.23))));
        let web=smoothstep(.135,.146,hole);col=mix(col,vec3f(.22,.50,.45),web*(.20+.23*(1.-smoothstep(.15,.18,hole))));
      }
    }
    let path=wall.y-wall.x;let steps=select(1,12,f.motion.y>0.);
    let ds=path/f32(steps);var thickness=0.;var hit=-1.;
    var a=signedHeight(front);
    for(var i=0;i<steps;i++){
      let end=wall.x+f32(i+1)*ds;
      let b=signedHeight(ro+end*rd);
      if(a<=0. && b<=0.){thickness+=ds;}
      else if((a<=0.)!=(b<=0.)){
        let frac=clamp(a/(a-b),0.,1.);
        thickness+=ds*select(1.-frac,frac,a<=0.);
        if(hit<0.){hit=end-ds*(1.-frac);}
      }
      a=b;
    }
    if(thickness>0.){
      let absorb=exp(-thickness*vec3f(1.1,3.6,5.7));
      col=col*absorb+vec3f(.30,.105,.037)*(1.-absorb);
      if(hit>=0. && signedHeight(front)>=-.002){
        let p=ro+hit*rd;let eps=.016;
        let n=normalize(vec3f(signedHeight(p+vec3f(eps,0,0))-signedHeight(p-vec3f(eps,0,0)),
          signedHeight(p+vec3f(0,eps,0))-signedHeight(p-vec3f(0,eps,0)),
          signedHeight(p+vec3f(0,0,eps))-signedHeight(p-vec3f(0,0,eps))));
        let light=normalize(vec3f(-.36,.72,.60));
        let shine=pow(max(0.,dot(camera(n),normalize(light+vec3f(0,0,1)))),18.);
        col=mix(col,vec3f(.67,.46,.27),.12)+vec3f(.20*shine);
      }
    }
    let radius=length(front.xz);
    let rim=(1.-smoothstep(.008,.032,abs(abs(front.y)-.95)))*
      smoothstep(radialProfile(front.y)-.052,radialProfile(front.y)-.014,radius);
    col=mix(col,vec3f(.23,.38,.32),.54*rim+.16*fres);
  }
  return vec4f(col,1.);
}
