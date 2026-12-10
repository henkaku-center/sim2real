struct Frame { gravity:vec4f, camera:vec4f, size:vec4f, control:vec4f, design:vec4f, tube:vec4f, linear:vec4f, shake:vec4f }
struct Drop { position:vec4f, velocity:vec4f }
@group(0) @binding(0) var<uniform> f:Frame;
@group(0) @binding(1) var<storage,read> s:array<vec4f>;
@group(0) @binding(2) var<storage,read> path:array<vec4f>;
@group(0) @binding(4) var<storage,read> drops:array<Drop>;
fn rotate2(p:vec2f,a:f32)->vec2f{return vec2f(cos(a)*p.x-sin(a)*p.y,sin(a)*p.x+cos(a)*p.y);}
fn camera(p:vec3f)->vec3f{
  let t=rotate2(p.xy,-f.camera.x);let q=rotate2(vec2f(t.x,p.z),f.camera.y);
  let v=rotate2(vec2f(t.y,q.y),f.camera.z);return vec3f(q.x,v);
}
fn cup(p:vec3f)->vec3f{
  let v=rotate2(p.yz,-f.camera.z);let q=rotate2(vec2f(p.x,v.y),-f.camera.y);
  return vec3f(rotate2(vec2f(q.x,v.x),f.camera.x),q.y);
}
fn extent()->vec2f{return 1.65*max(vec2f(1.),f.size.xy/f.size.yx);}
fn offset()->vec2f{return vec2f(.25*sin(f.camera.x),0);}
fn radius(y:f32)->f32{return mix(f.design.x,f.design.y,(y+f.design.z*.5)/f.design.z);}
fn signedHeight(p:vec3f)->f32{
  let wave=dot(s[3],vec4f(sin(p.x*4.5),sin(p.z*4.5),sin(p.x*11.),sin(p.z*11.)))+
    s[8].z*.045*sin(p.x*25.+s[8].x)*sin(p.z*23.+s[8].y);
  return dot(p,s[0].xyz)-s[0].w-wave;
}
fn hash2(p:vec2f)->f32{return fract(sin(dot(p,vec2f(127.1,311.7)))*43758.5453);}
fn noise(p:vec2f)->f32{
  let cell=floor(p);let t=fract(p);let u=t*t*(3.-2.*t);
  return mix(mix(hash2(cell),hash2(cell+vec2f(1,0)),u.x),
    mix(hash2(cell+vec2f(0,1)),hash2(cell+vec2f(1,1)),u.x),u.y);
}
fn foamColor(p:vec3f,base:vec3f)->vec3f{
  if(s[6].y<.003){return base;}
  let n=s[0].xyz;
  let a=normalize(cross(n,select(vec3f(1,0,0),vec3f(0,0,1),abs(n.x)>.8)));
  let uv=vec2f(dot(p,a),dot(p,cross(n,a)))+s[8].xy*.025;
  let coverageNoise=noise(uv*6.)*.65+noise(uv*14.+3.1)*.35;
  let mask=smoothstep(1.02-s[6].y*1.25,1.12-s[6].y*1.25,coverageNoise);
  let q=uv*35.;let cell=floor(q);var nearest=10.;
  for(var y=-1;y<=1;y++){
    for(var x=-1;x<=1;x++){
      let c=cell+vec2f(f32(x),f32(y));
      let center=c+vec2f(.2)+.6*vec2f(hash2(c),hash2(c+7.3));
      nearest=min(nearest,length(q-center));
    }
  }
  // Air-bubble cavities and cream-colored films; coverage is persistent GPU
  // state, not a free-running white texture or acceleration-colored overlay.
  let film=smoothstep(.12,.32,nearest);
  let cream=mix(vec3f(.68,.48,.27),vec3f(.99,.94,.78),film);
  return mix(base,cream,mask*smoothstep(0.,.04,s[6].y));
}
fn intersect(ro:vec3f,rd:vec3f)->vec2f{
  let taper=(f.design.y-f.design.x)/f.design.z;let r=radius(ro.y);let v=taper*rd.y;
  let a=dot(rd.xz,rd.xz)-v*v;let b=dot(ro.xz,rd.xz)-r*v;let c=dot(ro.xz,ro.xz)-r*r;
  var lo=0.;var hi=8.;
  let half=f.design.z*.5;
  if(abs(rd.y)>.0001){
    let t0=(-half-ro.y)/rd.y;let t1=(half-ro.y)/rd.y;
    lo=max(lo,min(t0,t1));hi=min(hi,max(t0,t1));
  }else if(abs(ro.y)>half){return vec2f(1.,0.);}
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
      else if(lo<=min(aa,bb)){hi=min(hi,min(aa,bb));}else{lo=max(lo,max(aa,bb));}
    }
  }
  return vec2f(lo,hi);
}
@vertex fn screen(@builtin(vertex_index) k:u32)->@builtin(position) vec4f{
  let p=array<vec2f,3>(vec2f(-1,-1),vec2f(3,-1),vec2f(-1,3))[k];return vec4f(p,0.,1.);
}
@fragment fn shade(@builtin(position) frag:vec4f)->@location(0) vec4f{
  let uv=frag.xy/f.size.xy;let plane=(uv*vec2f(2,-2)+vec2f(-1,1))*extent();
  let ro=cup(vec3f(plane+offset(),3.));let rd=cup(vec3f(0,0,-1));let wall=intersect(ro,rd);
  var col=mix(vec3f(.984,.978,.945),vec3f(.88,.92,.88),min(1.,length(uv-.5)*1.25));
  let shadow=exp(-pow(plane.x/.66,2.)-pow((plane.y+1.17)/.09,2.));col*=1.-.075*shadow;
  if(wall.y>wall.x){
    let front=ro+rd*wall.x;let back=ro+rd*wall.y;
    let side=normalize(vec3f(front.x,-.116*radius(front.y),front.z));
    let fres=pow(1.-clamp(abs(dot(side,rd)),0.,1.),3.);
    col=mix(col,vec3f(.35,.53,.48),.045+.3*fres);
    let distance=wall.y-wall.x;let ds=distance/10.;var thickness=0.;var hit=-1.;
    var a=signedHeight(front);
    for(var i=0;i<10;i++){
      let end=wall.x+f32(i+1)*ds;let b=signedHeight(ro+end*rd);
      if(a<=0. && b<=0.){thickness+=ds;}
      else if((a<=0.)!=(b<=0.)){
        let frac=clamp(a/(a-b),0.,1.);thickness+=ds*select(1.-frac,frac,a<=0.);
        if(hit<0.){hit=end-ds*(1.-frac);}
      }
      a=b;
    }
    if(thickness>0. && s[1].x>.00001){
      let absorb=exp(-thickness*vec3f(.65,2.1,3.7));
      col=col*absorb+vec3f(.36,.14,.055)*(1.-absorb);
      if(hit>=0. && signedHeight(front)>=-.002){
        let p=ro+hit*rd;let eps=.012;
        let n=normalize(vec3f(signedHeight(p+vec3f(eps,0,0))-signedHeight(p-vec3f(eps,0,0)),
          signedHeight(p+vec3f(0,eps,0))-signedHeight(p-vec3f(0,eps,0)),
          signedHeight(p+vec3f(0,0,eps))-signedHeight(p-vec3f(0,0,eps))));
        let shine=pow(max(0.,dot(camera(n),normalize(vec3f(-.36,.72,1.6)))),24.);
        col=mix(col,vec3f(.74,.45,.22),.32)+vec3f(.27*shine);
        col=foamColor(p,col);
      }
    }
    let radial=length(front.xz);
    let rim=(1.-smoothstep(.008,.032,abs(abs(front.y)-f.design.z*.5)))*
      smoothstep(radius(front.y)-.052,radius(front.y)-.014,radial);
    col=mix(col,vec3f(.23,.38,.32),.54*rim+.16*fres);
    // The original transparent lid, with the mouthpiece continuing above it.
    if(abs(front.y-f.design.z*.5)<.003){col=mix(col,vec3f(.62,.74,.65),.12);}
  }
  return vec4f(col,1.);
}
struct TubeVertex {
  @builtin(position) position:vec4f,
  @location(0) normal:vec3f,
  @location(1) along:f32,
  @location(2) jet:f32,
  @location(3) local:vec3f,
}
fn jetPoint(t:f32)->vec3f{
  let end=path[u32(f.tube.z)-1u].xyz;
  let direction=normalize(end-path[u32(f.tube.z)-2u].xyz);
  let speed=s[1].w/(3.14159265*f.tube.y*f.tube.y);
  return end+direction*speed*t-98.1*f.gravity.xyz*t*t;
}
@vertex fn tubeVertex(@builtin(vertex_index) vertex:u32,@builtin(instance_index) instance:u32)->TubeVertex{
  let corner=array<vec2f,6>(vec2f(0,0),vec2f(1,0),vec2f(0,1),vec2f(0,1),vec2f(1,0),vec2f(1,1))[vertex%6u];
  let phi=(f32(vertex/6u)+corner.x)*6.2831853/10.;
  let count=u32(f.tube.z)-1u;
  var a:vec3f;var b:vec3f;var along:f32;var radial=f.tube.x;
  let jet=instance>=count;
  if(!jet){
    a=path[instance].xyz;b=path[instance+1u].xyz;
    along=mix(path[instance].w,path[instance+1u].w,corner.y);
  }else{
    let duration=min(.5,s[5].y);
    let t0=f32(instance-count)/32.*duration;let t1=f32(instance-count+1u)/32.*duration;
    a=jetPoint(t0);b=jetPoint(t1);along=f.tube.w+mix(t0,t1,corner.y);
    radial=f.tube.y*sqrt(max(.05,s[1].w/(.01+length(f.gravity.xyz)*mix(t0,t1,corner.y)*.03)));
    radial=min(f.tube.y,radial);
    if(s[1].w<=.000001){radial=0.;}
  }
  var tangent=b-a;
  if(!jet){
    let station=instance+u32(corner.y);
    tangent=path[min(count,station+1u)].xyz-path[select(station-1u,0u,station==0u)].xyz;
  }
  let direction=normalize(tangent+vec3f(0,1e-9,0));
  let u=normalize(cross(direction,select(vec3f(0,0,1),vec3f(1,0,0),abs(direction.z)>.9)));
  let normal=u*cos(phi)+cross(direction,u)*sin(phi);
  let p=mix(a,b,corner.y)+normal*radial;
  let q=camera(p);
  return TubeVertex(vec4f((q.xy-offset())/extent(),clamp((3.-q.z)/8.,0.,1.),1.),camera(normal),along,select(0.,1.,jet),p);
}
@fragment fn tubeShade(v:TubeVertex)->@location(0) vec4f{
  if(v.jet>.5 && s[1].w<=.000001){discard;}
  let light=.62+.38*max(0.,dot(normalize(v.normal),normalize(vec3f(-.3,.7,1))));
  let wet=v.along<=s[1].y || v.jet>.5;
  var col=select(vec3f(.83,.78,.62),vec3f(.055,.51,.44),wet);
  // The colored front is actual tube inventory, not an unrelated looping texture.
  // Highlights move only when hydraulic flow exists.
  let moving=select(0.,.08*(.5+.5*sin(v.along*35.-s[5].x*s[1].w*4000.)),s[1].w>.00001 && wet);
  col=col*light+moving;
  let edge=pow(max(0.,v.normal.z),10.);col+=vec3f(.12)*edge;
  return vec4f(col,1.);
}
struct SprayVertex {
  @builtin(position) position:vec4f,
  @location(0) uv:vec2f,
  @location(1) volume:f32,
  @location(2) local:vec3f,
}
@vertex fn dropVertex(@builtin(vertex_index) k:u32,@builtin(instance_index) i:u32)->SprayVertex{
  let uv=array<vec2f,6>(vec2f(-1,-1),vec2f(1,-1),vec2f(-1,1),vec2f(-1,1),vec2f(1,-1),vec2f(1,1))[k];
  let d=drops[i];let radius=pow(max(0.,d.position.w)*.2387324,1./3.);
  let q=camera(d.position.xyz);
  return SprayVertex(vec4f((q.xy+uv*radius-offset())/extent(),clamp((3.-q.z)/8.,0.,1.),1.),
    uv,d.position.w,d.position.xyz);
}
@fragment fn dropShade(v:SprayVertex)->@location(0) vec4f{
  let rr=dot(v.uv,v.uv);
  if(v.volume<=0. || rr>1.){discard;}
  let n=vec3f(v.uv,sqrt(1.-rr));
  let light=.5+.5*max(0.,dot(n,normalize(vec3f(-.4,.7,1))));
  let shine=pow(max(0.,dot(n,normalize(vec3f(-.25,.5,1)))),18.);
  let coffee=vec3f(.48,.24,.07)*light+vec3f(.85,.73,.50)*shine;
  return vec4f(coffee,1.);
}
