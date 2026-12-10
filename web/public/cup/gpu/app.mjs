import {centerline} from '../flow.mjs';
import {viewPitch} from '../gravity.mjs';
// Keep the expanded uniform/state layout paired with its shaders even when a
// returning phone still has the preceding release in its HTTP cache.
const assetVersion=new URL(import.meta.url).search;
const canvas=document.querySelector('canvas'),notice=document.querySelector('#notice');
const diagnostic=new URLSearchParams(location.search).has('test');
async function start(){
  const {cupMotion}=await import('./motion.mjs'+assetVersion);
  const motion=cupMotion(canvas);
  const adapter=await navigator.gpu?.requestAdapter();
  if(!adapter || adapter.info?.isFallbackAdapter)throw Error('WebGPU unavailable');
  const gpu=await adapter.requestDevice();
  const design=await (await fetch('../cup.json')).json();
  const points=centerline(design),data=new Float32Array(points.length*4);
  let length=0;
  points.forEach(([x,z],i)=>{
    if(i)length+=Math.hypot(x-points[i-1][0],z-points[i-1][1])/50;
    data.set([x/50,(z-design.height/2)/50,0,length],i*4);
  });
  const uniform=gpu.createBuffer({label:'folded cup frame',size:128,usage:GPUBufferUsage.UNIFORM|GPUBufferUsage.COPY_DST});
  const stateBytes=144,dropCount=64;
  const state=gpu.createBuffer({label:'folded cup state',size:stateBytes,usage:GPUBufferUsage.STORAGE|GPUBufferUsage.COPY_SRC});
  const drops=gpu.createBuffer({label:'volume carrying spray',size:dropCount*32,usage:GPUBufferUsage.STORAGE|GPUBufferUsage.COPY_SRC});
  const path=gpu.createBuffer({label:'CAD centerline',size:data.byteLength,usage:GPUBufferUsage.STORAGE|GPUBufferUsage.COPY_DST});
  const levels=gpu.createBuffer({label:'hydrostatic geometry lookup',size:65*129*4,usage:GPUBufferUsage.STORAGE});
  gpu.queue.writeBuffer(path,0,data);
  async function shader(file){
    const response=await fetch(file+assetVersion);if(!response.ok)throw Error(file);
    const module=gpu.createShaderModule({code:await response.text(),label:file});
    const info=await module.getCompilationInfo();
    for(const m of info.messages)if(m.type==='error')throw Error(`${file}:${m.lineNum} ${m.message}`);
    return module;
  }
  const [physics,visual]=await Promise.all([shader('./physics.wgsl'),shader('./draw.wgsl')]);
  const computeLayout=gpu.createPipelineLayout({bindGroupLayouts:[gpu.createBindGroupLayout({entries:[
    {binding:0,visibility:GPUShaderStage.COMPUTE,buffer:{type:'uniform'}},
    ...[1,2,3,4].map(binding=>({binding,visibility:GPUShaderStage.COMPUTE,buffer:{type:binding===2?'read-only-storage':'storage'}}))
  ]})]});
  const compute=await gpu.createComputePipelineAsync({layout:computeLayout,compute:{module:physics,entryPoint:'advance'}});
  const prepare=await gpu.createComputePipelineAsync({layout:computeLayout,compute:{module:physics,entryPoint:'prepare'}});
  const bindings=pipeline=>gpu.createBindGroup({layout:pipeline.getBindGroupLayout(0),entries:[
    {binding:0,resource:{buffer:uniform}},{binding:1,resource:{buffer:state}},{binding:2,resource:{buffer:path}},
    {binding:4,resource:{buffer:drops}}]});
  const cb=gpu.createBindGroup({layout:compute.getBindGroupLayout(0),entries:[uniform,state,path,levels,drops].map((buffer,binding)=>({binding,resource:{buffer}}))});
  const format=navigator.gpu.getPreferredCanvasFormat(),context=canvas.getContext('webgpu');
  context.configure({device:gpu,format,alphaMode:'opaque'});
  const renderLayout=gpu.createPipelineLayout({bindGroupLayouts:[gpu.createBindGroupLayout({entries:[
    {binding:0,visibility:GPUShaderStage.VERTEX|GPUShaderStage.FRAGMENT,buffer:{type:'uniform'}},
    ...[1,2,4].map(binding=>({binding,visibility:GPUShaderStage.VERTEX|GPUShaderStage.FRAGMENT,buffer:{type:'read-only-storage'}}))
  ]})]});
  async function pipeline(vertex,fragment,depth=false){
    return gpu.createRenderPipelineAsync({layout:renderLayout,vertex:{module:visual,entryPoint:vertex},
      fragment:{module:visual,entryPoint:fragment,targets:[{format}]},
      primitive:{topology:'triangle-list'},...(depth?{depthStencil:{format:'depth24plus',depthWriteEnabled:true,depthCompare:'less'}}:{})});
  }
  const scene=await pipeline('screen','shade'),tube=await pipeline('tubeVertex','tubeShade',true);
  const spray=await pipeline('dropVertex','dropShade',true);
  const sb=bindings(scene),tb=bindings(tube),db=bindings(spray);
  let tilt=0,target=0,yaw=-.22,drag=null,impulse=0,reset=true,primed=false,testUp=null;
  let lastTap=-Infinity,tapX=0,tapY=0;
  function move(dx,dy){target+=dx*Math.PI/Math.min(canvas.clientWidth,canvas.clientHeight);yaw+=dy*.009;}
  canvas.onpointerdown=e=>{
    if(drag)return;
    drag={id:e.pointerId,x:e.clientX,y:e.clientY,startX:e.clientX,startY:e.clientY};
    canvas.setPointerCapture(e.pointerId);impulse+=.7;
  };
  canvas.onpointermove=e=>{
    if(e.pointerId!==drag?.id)return;
    move(e.clientX-drag.x,e.clientY-drag.y);drag.x=e.clientX;drag.y=e.clientY;
  };
  canvas.onpointerup=e=>{
    if(e.pointerId!==drag?.id)return;
    if(Math.hypot(e.clientX-drag.startX,e.clientY-drag.startY)<10){
      if(performance.now()-lastTap<350 && Math.hypot(e.clientX-tapX,e.clientY-tapY)<30){reset=true;target=0;impulse=0;}
      lastTap=performance.now();tapX=e.clientX;tapY=e.clientY;
    }
    drag=null;
  };
  canvas.onlostpointercapture=e=>{if(e.pointerId===drag?.id)drag=null;};
  canvas.onkeydown=e=>{
    const delta={ArrowLeft:[-24,0],ArrowRight:[24,0],ArrowUp:[0,-24],ArrowDown:[0,24]}[e.key];
    if(delta){e.preventDefault();move(...delta);}
    if(e.key.toLowerCase()==='r'){reset=true;target=0;impulse=0;}
  };
  let depth,resolution=1,inFlight=0,previous,carry=0,slow=0,fast=0,frames=0,submitted=0,prepared=false,active=true,meanGap=1/60;
  let wallSeconds=0,discardedSeconds=0;
  const maxCatchUp=.25,canvasLabel=canvas.getAttribute('aria-label');
  // Browsers may stop RAF entirely while hidden, so the frame guard alone
  // cannot distinguish a resumed tab from a slow visible frame.
  document.addEventListener('visibilitychange',()=>{previous=undefined;carry=0;meanGap=1/60;motion.clear();});
  const params=new Float32Array(32);
  let lastMotion;
  function render(elapsed,now=performance.now()){
    tilt+=(target-tilt)*(1-Math.exp(-18*elapsed));
    if(reset)motion.clear();
    const sensed=motion.sample(yaw,tilt,elapsed,now);
    lastMotion=sensed;
    const c=Math.cos(tilt),s=Math.sin(tilt);
    const up=testUp?[testUp[0]*c-testUp[2]*s,testUp[0]*s+testUp[2]*c,testUp[1]]:sensed.up;
    const width=canvas.clientWidth,height=canvas.clientHeight;
    const dpr=Math.min(devicePixelRatio,1.5,900/Math.max(width,height))*resolution;
    const w=Math.max(1,Math.round(width*dpr)),h=Math.max(1,Math.round(height*dpr));
    if(!depth||w!==canvas.width||h!==canvas.height){
      canvas.width=w;canvas.height=h;depth?.destroy();
      depth=gpu.createTexture({size:[w,h],format:'depth24plus',usage:GPUTextureUsage.RENDER_ATTACHMENT});
    }
    // Up to 125 cheap fixed steps covers a 6 Hz callback source without
    // slowing the liquid clock. Suspension is handled separately in frame().
    const pending=carry+elapsed;
    discardedSeconds+=Math.max(0,pending-maxCatchUp);
    carry=Math.min(maxCatchUp,pending);
    const steps=Math.floor((carry+1e-9)/.002);carry-=steps*.002;
    params.set([...up,0,
      tilt,yaw,viewPitch,0,w,h,0,0,steps,impulse,+reset,+primed,
      design.baseRadius/50,design.rimRadius/50,design.height/50,design.wall/50,
      design.tubeRadius/50,design.boreRadius/50,points.length,length,
      ...sensed.linear,sensed.rms,...sensed.energy,sensed.covered]);
    gpu.queue.writeBuffer(uniform,0,params);reset=false;impulse=0;
    const command=gpu.createCommandEncoder(),cp=command.beginComputePass();
    cp.setBindGroup(0,cb);
    if(!prepared){cp.setPipeline(prepare);cp.dispatchWorkgroups(Math.ceil(65*129/64));prepared=true;}
    cp.setPipeline(compute);cp.dispatchWorkgroups(1);cp.end();
    const view=context.getCurrentTexture().createView();
    const rp=command.beginRenderPass({colorAttachments:[{view,loadOp:'clear',storeOp:'store',clearValue:[.94,.95,.92,1]}]});
    rp.setPipeline(scene);rp.setBindGroup(0,sb);rp.draw(3);rp.end();
    const tp=command.beginRenderPass({colorAttachments:[{view,loadOp:'load',storeOp:'store'}],
      depthStencilAttachment:{view:depth.createView(),depthClearValue:1,depthLoadOp:'clear',depthStoreOp:'discard'}});
    tp.setPipeline(spray);tp.setBindGroup(0,db);tp.draw(6,dropCount);
    tp.setPipeline(tube);tp.setBindGroup(0,tb);tp.draw(6*10,(points.length-1)+32);tp.end();
    gpu.queue.submit([command.finish()]);frames++;submitted+=steps;
  }
  function frame(now){
    if(!active)return;
    if(!diagnostic)requestAnimationFrame(frame);
    if(document.hidden){previous=now;carry=0;meanGap=1/60;return;}
    if(inFlight>=2)return;
    const gap=(now-(previous??now-16.667))/1000;previous=now;
    wallSeconds+=Math.max(0,gap);
    meanGap+=.1*(gap-meanGap);
    const delivery=frames>20 && meanGap>.05?'slow':'normal';
    canvas.dataset.frameDelivery=delivery;
    const unavailable=canvas.dataset.shakeSensor==='linear-acceleration-unavailable';
    const label=canvasLabel+(delivery==='slow'?' Frame delivery is slow on this device.':'')+
      (unavailable?' Linear acceleration is unavailable; tilt still works, but shake effects need motion data.':'');
    if(canvas.getAttribute('aria-label')!==label)canvas.setAttribute('aria-label',label);
    slow=gap>.034?slow+1:0;fast=gap<.020?fast+1:0;
    if(slow>=8){
      resolution=Math.max(.5,resolution*.8);slow=0;
    }
    if(fast>=180){
      resolution=Math.min(1,resolution*1.1);fast=0;
    }
    render(Math.max(0,gap),now);inFlight++;
    canvas.dataset.clock=JSON.stringify({wallSeconds,simulatedSeconds:submitted*.002,discardedSeconds});
    gpu.queue.onSubmittedWorkDone().then(()=>{inFlight--;canvas.dataset.renderer='webgpu';})
      .catch(()=>{active=false;showLimit('GPU connection lost. Reload to continue.');});
  }
  if(diagnostic)window.cupTest={
    async motionFrame(now,elapsed=1/60){
      render(elapsed,now);await gpu.queue.onSubmittedWorkDone();return this.read();
    },
    async frameAt(now){
      frame(now);await gpu.queue.onSubmittedWorkDone();return this.read();
    },
    async advance(seconds,angle=target,options={}){
      target=angle;if(options.reset){reset=true;tilt=angle;carry=0;impulse=0;}
      if(options.primed!==undefined)primed=options.primed;
      if(options.boreRadius!==undefined)design.boreRadius=options.boreRadius;
      if(options.up!==undefined)testUp=options.up;
      if(options.impulse)impulse=options.impulse;
      if(options.wallFrames && options.reset){previous=0;wallSeconds=0;discardedSeconds=0;}
      const dt=options.dt??1/60;
      if(seconds===0)render(0);
      for(let time=0;time<seconds-1e-8;time+=dt){
        const elapsed=Math.min(dt,seconds-time);
        if(options.wallFrames){previous??=0;frame(previous+elapsed*1000);}
        else render(elapsed);
        await gpu.queue.onSubmittedWorkDone();
      }
      return this.read();
    },
    async read(){
      const out=gpu.createBuffer({size:stateBytes,usage:GPUBufferUsage.COPY_DST|GPUBufferUsage.MAP_READ});
      const c=gpu.createCommandEncoder();c.copyBufferToBuffer(state,0,out,0,stateBytes);gpu.queue.submit([c.finish()]);
      await out.mapAsync(GPUMapMode.READ);const values=Array.from(new Float32Array(out.getMappedRange()));out.unmap();out.destroy();
      return {values,frames,submitted,resolution,wallSeconds,discardedSeconds,motion:lastMotion,
        adapter:{vendor:adapter.info.vendor,architecture:adapter.info.architecture,fallback:adapter.info.isFallbackAdapter}};
    },
    async readDrops(){
      const out=gpu.createBuffer({size:drops.size,usage:GPUBufferUsage.COPY_DST|GPUBufferUsage.MAP_READ});
      const c=gpu.createCommandEncoder();c.copyBufferToBuffer(drops,0,out,0,drops.size);gpu.queue.submit([c.finish()]);
      await out.mapAsync(GPUMapMode.READ);const values=Array.from(new Float32Array(out.getMappedRange()));out.unmap();out.destroy();
      return values;
    }
  };
  if(!diagnostic)requestAnimationFrame(frame);
  else {render(0);await gpu.queue.onSubmittedWorkDone();canvas.dataset.renderer='webgpu';}
  gpu.lost.then(()=>{active=false;showLimit('GPU connection lost. Reload to continue.');});
  gpu.addEventListener('uncapturederror',e=>{active=false;console.error(e.error);showLimit('GPU error. Reload to continue.');});
}
function showLimit(message){
  notice.replaceChildren(document.createTextNode(`${message} `));
  const link=document.createElement('a');link.href='../';link.textContent='Open the CPU baseline';notice.append(link);
}
start().catch(error=>{console.error(error);showLimit('This view needs WebGPU.');});
