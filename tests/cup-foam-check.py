"""Synthetic device events -> production motion adapter -> real GPU -> pixels.

No physical handset claim. Uses existing Playwright and isolated system Chrome.
Usage: python tests/cup-foam-check.py HTTPS_GPU_ROUTE OUTPUT_DIRECTORY
"""
import base64
import json
import math
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

url, folder = sys.argv[1:3]
out = Path(folder)
out.mkdir(parents=True, exist_ok=True)
results = {}

DRIVER = """()=>{
  window.traceTime=10000;
  window.motionEvent=(at,a,g,missing=false)=>{
    const e=new DeviceMotionEvent('devicemotion',{
      acceleration:missing?null:{x:a[0]*9.80665,y:a[1]*9.80665,z:a[2]*9.80665},
      accelerationIncludingGravity:{x:(a[0]+g[0])*9.80665,y:(a[1]+g[1])*9.80665,z:(a[2]+g[2])*9.80665},
      interval:1000/60});
    Object.defineProperty(e,'timeStamp',{value:at});dispatchEvent(e);
  };
  window.shakeTrace=async(kind,seconds,hz=60,axis=-1)=>{
    let state,maxAir=0,maxFoam=0,peakTime=0;
    const frames=Math.round(seconds*hz),perFrame=60/hz;
    for(let frame=0;frame<frames;frame++){
      for(let j=0;j<perFrame;j++){
        const at=traceTime+j*1000/60,t=at/1000;
        const scale=(kind==='vigorous'||kind==='missing')?1.8:kind==='gentle'?.1:0;
        const a=[Math.sin(t*31),Math.cos(t*37),Math.sin(t*41+.5)].map((v,i)=>v*scale*(axis<0||axis===i?1:0));
        const tilt=kind==='tilt'?.7*Math.sin(t*3):0;
        const g=[Math.sin(tilt),Math.cos(tilt)*Math.cos(.23),Math.cos(tilt)*Math.sin(.23)];
        motionEvent(at,a,g,kind==='missing');
      }
      traceTime+=1000/hz;
      state=await cupTest.motionFrame(traceTime,1/hz);
      const v=state.values,total=v[4]+v[5]*Math.PI*(2.4/50)**2+v[6]+v[26];
      if(!v.every(Number.isFinite)||Math.abs(total-1.6)>2e-6)throw Error('inventory/nonfinite '+total);
      if(v[26]>maxAir){maxAir=v[26];peakTime=traceTime;}
      maxFoam=Math.max(maxFoam,v[25]);
    }
    return {state,maxAir,maxFoam,peakTime};
  };
  window.quiet=async seconds=>{
    let state;
    for(let t=0;t<seconds-1e-8;t+=.25){traceTime+=250;state=await cupTest.motionFrame(traceTime,.25);}
    return state;
  };
}"""


def inspect(result):
    v = result["values"]
    assert all(math.isfinite(x) for x in v)
    total = v[4] + v[5] * math.pi * (2.4 / 50) ** 2 + v[6] + v[26]
    assert abs(total - 1.6) < 2e-6, total
    assert 0 <= v[25] <= 1
    assert v[26] >= 0
    return v


def pixel_difference(page, before, after):
    return page.evaluate("""async pair=>{
      const images=await Promise.all(pair.map(src=>new Promise(resolve=>{
        const image=new Image();image.onload=()=>resolve(image);image.src='data:image/png;base64,'+src;
      })));
      const arrays=images.map(image=>{
        const c=document.createElement('canvas');c.width=image.width;c.height=image.height;
        const x=c.getContext('2d');x.drawImage(image,0,0);return x.getImageData(0,0,c.width,c.height).data;
      });
      let changed=0,cream=0;
      for(let i=0;i<arrays[0].length;i+=4){
        const a=arrays[0],b=arrays[1],delta=Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2]);
        if(delta>35)changed++;
        if(a[i+1]<150&&b[i+1]>175&&b[i+2]>125)cream++;
      }
      return {changed,newCreamPixels:cream};
    }""", [base64.b64encode(before).decode(), base64.b64encode(after).decode()])


with sync_playwright() as pw, pw.chromium.launch(channel="chrome", headless=True) as browser:
    with browser.new_context(viewport={"width": 390, "height": 844},
                             has_touch=True, service_workers="block") as ctx:
        p = ctx.new_page()
        p.add_init_script("Object.defineProperty(window,'Accelerometer',{value:undefined})")
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(url + "?test")
        p.wait_for_function("window.cupTest")
        p.touchscreen.tap(190, 420)
        p.evaluate(DRIVER)
        for kind in ["still", "tilt", "gentle", "missing"]:
            p.evaluate("cupTest.advance(0,0,{reset:true,primed:false})")
            r = p.evaluate("kind=>shakeTrace(kind,2)", kind)
            inspect(r["state"])
            assert r["maxFoam"] == 0 and r["maxAir"] == 0, (kind, r)
            assert r["state"]["values"][30] == 0
            results[kind] = {"foam": r["maxFoam"], "airborne": r["maxAir"]}
        p.evaluate("cupTest.advance(0,0,{reset:true,primed:false})")
        p.evaluate("shakeTrace('still',2)")
        before = p.screenshot(path=str(out / "calm.png"))
        # Low render cadence must retain the energy of the 60 Hz sensor events.
        r = p.evaluate("shakeTrace('vigorous',3,6)")
        v = inspect(r["state"])
        assert r["maxFoam"] > .65 and r["maxAir"] > .0002, r
        assert v[30] > 30 and r["state"]["motion"]["rms"] > .5
        assert p.locator("canvas").get_attribute("data-shake-sensor") == "linear-acceleration"
        results["vigorous_6Hz"] = r
        assert not r["state"]["adapter"]["fallback"]
        spray = p.evaluate("cupTest.readDrops()")
        assert all(math.isfinite(x) for x in spray)
        alive = sum(spray[i] > 0 for i in range(3, len(spray), 8))
        assert alive > 0, alive
        assert abs(sum(spray[3::8]) - v[26]) < 1e-6
        p.evaluate("cupTest.motionFrame(traceTime,0)")
        with_drops = p.screenshot(path=str(out / "breakup.png"))
        p.evaluate("""()=>{window.savedDraw=GPURenderPassEncoder.prototype.draw;
          GPURenderPassEncoder.prototype.draw=function(n,instances,...rest){
            if(n===6&&instances===64)return;
            return savedDraw.call(this,n,instances,...rest);
          }}""")
        p.evaluate("cupTest.motionFrame(traceTime,0)")
        without_drops = p.screenshot()
        p.evaluate("()=>{GPURenderPassEncoder.prototype.draw=savedDraw}")
        results["spray_render_ablation"] = pixel_difference(p, without_drops, with_drops)
        assert results["spray_render_ablation"]["changed"] > 5
        rest = p.evaluate("quiet(3)")
        rv = inspect(rest)
        assert rv[25] > .25 and rv[26] == 0 and rv[24] < .001, rv
        assert rv[29] == rv[30], rv  # every volume-carrying parcel returned
        foamed = p.screenshot(path=str(out / "persistent-foam.png"))
        results["foam_visible_pixels"] = pixel_difference(p, before, foamed)
        assert results["foam_visible_pixels"]["newCreamPixels"] > 100
        results["rest_3s"] = rest
        faded = p.evaluate("quiet(25)")
        fv = inspect(faded)
        assert fv[25] < .01 and fv[26] == 0 and fv[30] == rv[30], fv
        p.screenshot(path=str(out / "dissipated.png"))
        results["rest_28s"] = faded
        p.evaluate("cupTest.advance(0,0,{reset:true,primed:false})")
        p.evaluate("shakeTrace('vigorous',2,6)")
        p.evaluate("quiet(3)")
        pouring = p.evaluate("cupTest.advance(1,Math.PI/2)")
        pv = inspect(pouring)
        assert pv[6] * 125 > 1 and pv[7] > 0 and pv[25] > .1, pv
        p.screenshot(path=str(out / "foamy-straw-flow.png"))
        results["foamy_straw_flow"] = pouring
        for axis in range(3):
            p.evaluate("cupTest.advance(0,0,{reset:true,primed:false})")
            r = p.evaluate("axis=>shakeTrace('vigorous',2,60,axis)", axis)
            inspect(r["state"])
            assert r["maxFoam"] > .25 and r["maxAir"] > 0, (axis, r)
            results[f"axis_{axis}"] = {"foam": r["maxFoam"], "airborne": r["maxAir"]}
        p.keyboard.press("r")
        reset = p.evaluate("cupTest.motionFrame(traceTime,0)")
        v = inspect(reset)
        assert v[25] == 0 and v[26] == 0 and v[30] == 0
        assert not errors, errors
        results["browser"] = browser.version
        results["physical_phone"] = "not tested; events are synthetic and GPU execution is real"
        results["errors"] = errors
    with browser.new_context(viewport={"width": 390, "height": 844},
                             has_touch=True, service_workers="block") as ctx:
        p = ctx.new_page()
        p.add_init_script("""
          window.profile={times:[],done:[],flight:0,maxFlight:0,events:0};
          const make=GPUDevice.prototype.createBuffer;
          GPUDevice.prototype.createBuffer=function(d){
            const b=make.call(this,d);
            if(d.label==='folded cup state'){window.measuredDevice=this;window.measuredState=b;}
            return b;
          };
          const submit=GPUQueue.prototype.submit;
          GPUQueue.prototype.submit=function(...args){
            const t=performance.now();profile.times.push(t);
            profile.flight++;profile.maxFlight=Math.max(profile.maxFlight,profile.flight);
            const result=submit.apply(this,args);
            this.onSubmittedWorkDone().then(()=>{profile.flight--;profile.done.push(performance.now()-t)});
            return result;
          };
        """)
        p.goto(url)
        p.wait_for_function("document.querySelector('canvas').dataset.renderer==='webgpu'")
        p.touchscreen.tap(190, 420)
        p.evaluate(DRIVER)
        p.evaluate("""()=>{
          const start=performance.now();
          const timer=setInterval(()=>{
            const now=performance.now(),t=(now-start)/1000;
            if(t>4){clearInterval(timer);window.profileFinished=true;return;}
            const a=[1.8*Math.sin(t*31),1.8*Math.cos(t*37),1.8*Math.sin(t*41+.5)];
            motionEvent(now,a,[0,Math.cos(.23),Math.sin(.23)]);
            profile.events++;
          },1000/60);
        }""")
        p.wait_for_function("window.profileFinished", timeout=15000)
        measured = p.evaluate("""async()=>{
          const times=profile.times.slice(3),done=profile.done.slice(3).sort((a,b)=>a-b),maxOutstanding=profile.maxFlight;
          const out=measuredDevice.createBuffer({size:measuredState.size,usage:GPUBufferUsage.COPY_DST|GPUBufferUsage.MAP_READ});
          const encoder=measuredDevice.createCommandEncoder();
          encoder.copyBufferToBuffer(measuredState,0,out,0,measuredState.size);
          measuredDevice.queue.submit([encoder.finish()]);await out.mapAsync(GPUMapMode.READ);
          const values=Array.from(new Float32Array(out.getMappedRange()));out.unmap();out.destroy();
          return {values,fps:1000*(times.length-1)/(times.at(-1)-times[0]),
            completionP95ms:done[Math.floor(done.length*.95)],sensorEvents:profile.events,
            maxOutstanding,clock:JSON.parse(document.querySelector('canvas').dataset.clock),
            notice:document.querySelector('#notice').textContent};
        }""")
        inspect(measured)
        assert measured["values"][25] > .4 and measured["values"][30] > 10, measured
        assert measured["maxOutstanding"] <= 2 and not measured["notice"], measured
        p.screenshot(path=str(out / "live-synthetic-shake.png"))
        results["live_synthetic_shake_profile"] = measured
(out / "checks.json").write_text(json.dumps(results, indent=2) + "\n")
print(json.dumps({"functional_checks": "passed", "evidence": str(out),
                  "spray": results["spray_render_ablation"], "foam": results["foam_visible_pixels"]}, indent=2))
