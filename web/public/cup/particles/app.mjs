import {phoneGravity,viewPitch} from '../gravity.mjs';

const canvas=document.querySelector('canvas');
const gravity=phoneGravity(canvas);
const fallback=()=>location.replace(new URL('../',location.href));

async function start(){
  const adapter=await navigator.gpu?.requestAdapter();
  if(!adapter){fallback();return;}
  const gpu=await adapter.requestDevice();
  const context=canvas.getContext('webgpu');
  const format=navigator.gpu.getPreferredCanvasFormat();
  context.configure({device:gpu,format,alphaMode:'opaque'});
  async function shader(name){
    const res=await fetch(name);
    if(!res.ok)throw Error(`Could not load ${name}`);
    const module=gpu.createShaderModule({label:name,code:await res.text()});
    const info=await module.getCompilationInfo();
    for(const msg of info.messages)if(msg.type==='error')throw Error(`${name}:${msg.lineNum} ${msg.message}`);
    return module;
  }
  const [solver,draw]=await Promise.all([shader('./liquid.wgsl'),shader('./draw.wgsl')]);
  // Fixed mass and resolution for both vessels; only the collision mask changes.
  const count=136*11,groups=Math.ceil(count/64),cells=16**3;
  const buffer=(label,size,usage)=>gpu.createBuffer({label,size,usage});
  const storage=GPUBufferUsage.STORAGE;
  const uniform=buffer('cup frame',64,GPUBufferUsage.UNIFORM|GPUBufferUsage.COPY_DST);
  const state=[uniform,...['positions','predicted positions','velocities'].map(name=>buffer(name,count*16,storage)),
    buffer('grid mass',cells*4,storage),buffer('grid momentum',cells*12,storage),
    buffer('surface reference',16,storage)];
  const layout=gpu.createBindGroupLayout({entries:state.map((_,i)=>({binding:i,visibility:GPUShaderStage.COMPUTE,
    buffer:{type:i?'storage':'uniform'}}))});
  const bindings=gpu.createBindGroup({layout,entries:state.map((buffer,binding)=>({binding,resource:{buffer}}))});
  const pipelineLayout=gpu.createPipelineLayout({bindGroupLayouts:[layout]});
  const names=['seed','hydrostatic','clear','scatter','apply','settle'];
  const pipelines=Object.fromEntries(await Promise.all(names.map(async entryPoint=>[entryPoint,
    await gpu.createComputePipelineAsync({layout:pipelineLayout,compute:{module:solver,entryPoint}})])));
  const add={srcFactor:'one',dstFactor:'one',operation:'add'};
  const render=(vertex,fragment,target)=>gpu.createRenderPipelineAsync({layout:'auto',
    vertex:{module:draw,entryPoint:vertex},fragment:{module:draw,entryPoint:fragment,targets:[target]},
    primitive:{topology:'triangle-list'}});
  const [fluid,scene]=await Promise.all([render('splat','accumulate',{format:'rgba16float',blend:{color:add,alpha:add}}),
    render('screen','shade',{format})]);
  const sprites=gpu.createBindGroup({layout:fluid.getBindGroupLayout(0),entries:[
    {binding:1,resource:{buffer:state[1]}},{binding:4,resource:{buffer:state[6]}}]});
  const sampler=gpu.createSampler({minFilter:'linear',magFilter:'linear'});
  let field,fieldView,materials,resolution=1,slow=0,fast=0;
  function resize(){
    const dpr=resolution*Math.min(devicePixelRatio,1.6,860/Math.max(canvas.clientWidth,canvas.clientHeight));
    const w=Math.max(1,Math.round(canvas.clientWidth*dpr)),h=Math.max(1,Math.round(canvas.clientHeight*dpr));
    if(field && w===canvas.width && h===canvas.height)return;
    canvas.width=w;canvas.height=h;
    field?.destroy();
    // Fixed world-space sampling; lowering the phone's pixel budget must
    // not change the reconstruction radius or make grains visible.
    field=gpu.createTexture({size:[96,96],format:'rgba16float',
      usage:GPUTextureUsage.RENDER_ATTACHMENT|GPUTextureUsage.TEXTURE_BINDING});
    fieldView=field.createView();
    materials=gpu.createBindGroup({layout:scene.getBindGroupLayout(0),entries:[
      {binding:0,resource:{buffer:uniform}},{binding:2,resource:fieldView},{binding:3,resource:sampler},
      {binding:4,resource:{buffer:state[6]}}]});
  }
  let tilt=0,target=0,yaw=-.55,drag=null,omega=0,impulse=0;
  function move(x,y){target+=x*3/Math.min(canvas.clientWidth,canvas.clientHeight);yaw+=y*.009;}
  canvas.onpointerdown=e=>{
    if(drag)return;
    drag={id:e.pointerId,x:e.clientX,y:e.clientY};canvas.setPointerCapture(e.pointerId);
    impulse=e.clientX<canvas.clientWidth/2?-16:16;
  };
  canvas.onpointermove=e=>{
    if(e.pointerId!==drag?.id)return;
    move(e.clientX-drag.x,e.clientY-drag.y);drag.x=e.clientX;drag.y=e.clientY;
  };
  canvas.onlostpointercapture=e=>{if(e.pointerId===drag?.id)drag=null;};
  canvas.onkeydown=e=>{
    const d={ArrowLeft:[-22,0],ArrowRight:[22,0],ArrowUp:[0,-22],ArrowDown:[0,22]}[e.key];
    if(d){e.preventDefault();move(...d);}
  };
  const params=new Float32Array(16),dt=1/60;
  let previous=performance.now(),accum=0,seed=true,inFlight=0,lastVariant;
  let held=[0,-19.62,0],energy=0,waveMix=0,atRest=false,drawnYaw,drawnWidth,drawnHeight;
  function frame(now){
    requestAnimationFrame(frame);
    // Keep at most two submissions outstanding; stale input must not build up
    // behind a slow GPU. Resume with bounded catch-up after tab suspension.
    if(inFlight>=2 || document.hidden)return;
    const gap=(now-previous)/1000;
    slow=!atRest && gap>.037?slow+1:0;fast=!atRest && gap<.021?fast+1:0;
    if(slow>=6){resolution=Math.max(.55,resolution*.8);slow=0;}
    if(fast>=100){resolution=Math.min(1,resolution*1.12);fast=0;}
    const elapsed=Math.min(.05,Math.max(.001,gap));previous=now;
    const variant=location.hash==='#baffle';
    if(variant!==lastVariant){seed=true;lastVariant=variant;}
    const oldTilt=tilt;tilt+=(target-tilt)*(1-Math.exp(-18*elapsed));
    if(Math.abs(target-tilt)<.0002)tilt=target;
    const velocity=(tilt-oldTilt)/elapsed,angularAccel=(velocity-omega)/elapsed;omega=velocity;
    const [x,depth,z]=gravity(yaw);
    const ax=-19.62*(x*Math.cos(tilt)-z*Math.sin(tilt));
    const ay=-19.62*(x*Math.sin(tilt)+z*Math.cos(tilt));
    const input=[ax+impulse,ay,-19.62*depth];
    const change=Math.hypot(...input.map((value,i)=>value-held[i]));
    // Accumulate against the last accepted direction: reject hand tremor
    // without losing a slow deliberate tilt. Leave the solver asleep at rest.
    const moved=change>.30;
    if(moved){held=input;energy=Math.min(1,energy+change*.09);}
    energy*=Math.exp(-elapsed*2.1);
    if(energy<.008)energy=0;
    waveMix+=(energy-waveMix)*(1-Math.exp(-elapsed*16));
    if(energy===0 && waveMix<.012)waveMix=0;
    if(waveMix===0)resolution=1;
    resize();
    if(atRest && !seed && !moved && !waveMix && tilt===oldTilt && yaw===drawnYaw &&
      canvas.width===drawnWidth && canvas.height===drawnHeight)return;
    drawnYaw=yaw;drawnWidth=canvas.width;drawnHeight=canvas.height;
    params.set([...held,0,tilt,yaw,viewPitch,0,
      canvas.width,canvas.height,0,+variant,Math.max(-55,Math.min(55,angularAccel)),waveMix,0,0]);
    impulse*=Math.exp(-18*elapsed);
    gpu.queue.writeBuffer(uniform,0,params);
    const cmd=gpu.createCommandEncoder(),compute=cmd.beginComputePass();
    compute.setBindGroup(0,bindings);
    function run(name,n=groups){compute.setPipeline(pipelines[name]);compute.dispatchWorkgroups(n);}
    if(seed||moved)run('hydrostatic',1);
    if(seed){run('seed');seed=false;}
    if(!waveMix && !atRest)run('settle');
    atRest=!waveMix;
    accum=waveMix>0?Math.min(accum+elapsed,3*dt):0;
    while(accum>=dt){
      run('clear',Math.ceil(cells/64));run('scatter');run('apply');accum-=dt;
    }
    compute.end();
    function pass(view,pipeline,group,n,instances){
      const p=cmd.beginRenderPass({colorAttachments:[{view,clearValue:[0,0,0,0],loadOp:'clear',storeOp:'store'}]});
      p.setPipeline(pipeline);p.setBindGroup(0,group);p.draw(n,instances);p.end();
    }
    if(waveMix>0)pass(fieldView,fluid,sprites,6,count);
    pass(context.getCurrentTexture().createView(),scene,materials,3,1);
    gpu.queue.submit([cmd.finish()]);inFlight++;
    gpu.queue.onSubmittedWorkDone().then(()=>{inFlight--;if(seed===false)canvas.dataset.renderer='webgpu';});
  }
  gpu.lost.then(fallback);
  requestAnimationFrame(frame);
  if('serviceWorker' in navigator)navigator.serviceWorker.register('../sw.js').catch(()=>{});
}
start().catch(error=>{console.error(error);fallback();});
