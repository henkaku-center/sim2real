"""Actual-GPU checks, not a physical-phone benchmark.

Run with an existing Playwright interpreter and installed system Chrome:
  python tests/cup-gpu-check.py http://127.0.0.1:8767/cup/gpu/ /path/to/evidence
The ordinary shared helper cannot select system Chrome; bundled Chromium on
this host previously selected a software adapter. Own/close every context here.
"""
import json
import math
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1]
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
area = math.pi * (2.4 / 50) ** 2
results = {}
print("Starting isolated system-Chrome GPU checks", flush=True)


def check_inventory(result, bore=2.4):
    v = result["values"]
    assert all(math.isfinite(x) for x in v), v
    total = v[4] + v[5] * math.pi * (bore / 50) ** 2 + v[6] + (v[26] if len(v) > 26 else 0)
    assert abs(total - 1.6) < 2e-6, total
    assert min(v[4:7]) >= -1e-7
    assert not result["adapter"]["fallback"]
    return v


with sync_playwright() as pw, pw.chromium.launch(
    channel="chrome", headless=True,
    args=["--enable-unsafe-webgpu", "--enable-gpu"],
) as browser:
    with browser.new_context(viewport={"width": 390, "height": 844},
                             service_workers="block", has_touch=True) as context:
        p = context.new_page()
        p.add_init_script("Object.defineProperty(window,'Accelerometer',{value:undefined})")
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("console", lambda m: errors.append(m.text) if m.type == "error"
             and "404" not in m.text else None)
        p.goto(url + "?test")
        p.wait_for_function("window.cupTest")

        def advance(seconds, degrees=0, **options):
            result = p.evaluate(
                """([t,a,o])=>Promise.race([cupTest.advance(t,a,o),
                new Promise((_,reject)=>setTimeout(()=>reject(Error('GPU check exceeded 15s')),15000))])""",
                [seconds, math.radians(degrees), options],
            )
            check_inventory(result, options.get("boreRadius", 2.4))
            return result

        results["upright"] = advance(2, reset=True, primed=False)
        print("GPU initialized; upright inventory checked", flush=True)
        assert results["upright"]["values"][6] == 0
        p.screenshot(path=str(out / "upright.png"))
        results["pour"] = advance(1, 90)
        assert results["pour"]["values"][6] * 125 > 3
        assert results["pour"]["values"][7] > .01
        p.screenshot(path=str(out / "pour.png"))
        results["rest"] = advance(6)
        v = results["rest"]["values"]
        assert max(abs(x) for x in v[8:20]) < .002, v
        assert v[7] == 0
        assert v[6] == results["pour"]["values"][6]
        p.screenshot(path=str(out / "rest.png"))
        p.touchscreen.tap(190, 420)
        p.touchscreen.tap(190, 420)
        results["double_tap_refill"] = advance(.002)
        refill = results["double_tap_refill"]["values"]
        assert refill[6] == 0 and refill[4] * 125 > 199, refill

        results["dry_fold"] = advance(4, 90, reset=True, primed=False)
        assert results["dry_fold"]["values"][6] == 0
        assert 0 < results["dry_fold"]["values"][5] < 3.67
        for hz in [30, 60, 120]:
            results[f"primed_{hz}Hz"] = advance(
                4, 90, reset=True, primed=True, dt=1 / hz)
            lost = results[f"primed_{hz}Hz"]["values"][6] * 125
            assert 25 < lost < 27, lost  # independent CPU baseline ~25.75 mL
        amounts = [results[f"primed_{hz}Hz"]["values"][6] for hz in [30, 60, 120]]
        assert max(amounts) - min(amounts) < 1e-6
        results["zero_step_reset"] = advance(0, 90, reset=True, primed=True)
        initial = results["zero_step_reset"]["values"]
        assert abs(initial[0] + 1) < 1e-5 and abs(initial[1]) < 1e-5
        assert initial[20] == 0 and abs(initial[3] - .29) > .1
        for hz in [6, 60]:
            results[f"wall_{hz}Hz"] = advance(
                4, 90, reset=True, primed=True, dt=1 / hz, wallFrames=True)
            replay = results[f"wall_{hz}Hz"]
            assert abs(replay["wallSeconds"] - 4) < 1e-7
            assert abs(replay["values"][20] - 4) < .001
            assert replay["discardedSeconds"] < 1e-7
        assert abs(results["wall_6Hz"]["values"][6] - results["wall_60Hz"]["values"][6]) < 1e-6
        p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        before_pause = p.evaluate("cupTest.frameAt(1000)")
        p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        after_pause = p.evaluate("cupTest.frameAt(101000)")
        assert after_pause["values"][20] - before_pause["values"][20] < .02
        assert after_pause["wallSeconds"] - before_pause["wallSeconds"] < .02
        assert after_pause["discardedSeconds"] == before_pause["discardedSeconds"]
        results["synthetic_suspend_resume"] = "100 s callback gap excluded from active wall and simulation time"

        normal = advance(.1, 90, reset=True, primed=True)
        narrower = advance(.1, 90, reset=True, primed=True, boreRadius=1.2)
        ratio = normal["values"][7] / narrower["values"][7]
        assert 3.9 < ratio < 4.1, ratio
        results["bore_rate_ratio"] = ratio
        stronger = advance(.1, 90, reset=True, primed=True, boreRadius=2.4, up=[0, 0, 2])
        gravity_ratio = stronger["values"][7] / normal["values"][7]
        assert 1.39 < gravity_ratio < 1.43, gravity_ratio
        results["gravity_rate_ratio"] = gravity_ratio
        advance(.1, reset=True, primed=False, boreRadius=2.4, up=None)
        results["kick"] = advance(.05, impulse=1)
        assert abs(results["kick"]["values"][12]) > .0001
        results["kick_rest"] = advance(6)
        assert max(abs(x) for x in results["kick_rest"]["values"][8:20]) < .002
        # Synthetic event wiring only; no claim of real phone sensor access.
        p.touchscreen.tap(190, 420)
        p.wait_for_function("document.querySelector('canvas').dataset.sensor!=='tap-to-enable'")
        p.evaluate("""window.dispatchEvent(new DeviceOrientationEvent(
          'deviceorientation',{beta:35,gamma:8}))""")
        results["sensor"] = advance(4)
        assert p.locator("canvas").get_attribute("data-sensor") == "orientation"
        assert abs(results["sensor"]["values"][2]) > .1
        results["zero_effective_gravity"] = advance(.1, up=[0, 0, 0])
        assert not errors, errors
        print("Inventory, flow, rate, damping and synthetic sensor checks passed", flush=True)

    with browser.new_context(viewport={"width": 390, "height": 844},
                             service_workers="block", has_touch=True) as context:
        p = context.new_page()
        p.add_init_script("""
          window.gpuTimes=[];window.rafTimes=[];window.completions=[];window.outstanding=0;window.maxOutstanding=0;
          const submit=GPUQueue.prototype.submit;
          GPUQueue.prototype.submit=function(...args){
            const start=performance.now();gpuTimes.push(start);outstanding++;maxOutstanding=Math.max(maxOutstanding,outstanding);
            const result=submit.apply(this,args);
            this.onSubmittedWorkDone().then(()=>{outstanding--;completions.push(performance.now()-start)});
            return result;
          };
          const raf=window.requestAnimationFrame;
          window.requestAnimationFrame=fn=>raf.call(window,t=>{rafTimes.push(t);fn(t)});
        """)
        p.goto(url)
        p.wait_for_function("document.querySelector('canvas').dataset.renderer==='webgpu'")
        # Actual touch dispatch: tilt, orbit and double-tap refill.
        # Native setPointerCapture needs an active pointer; use CDP touch input.
        cdp = context.new_cdp_session(p)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": 100, "y": 410}]})
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": 280, "y": 440}]})
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        p.wait_for_function("gpuTimes.length>=60", timeout=30000)
        metrics = p.evaluate("""()=>{
          const a=gpuTimes.slice(10),g=a.slice(1).map((x,i)=>x-a[i]).sort((a,b)=>a-b);
          const done=completions.slice(10).sort((a,b)=>a-b);
          return {frames:a.length,seconds:(a.at(-1)-a[0])/1000,
            fps:1000*(a.length-1)/(a.at(-1)-a[0]),
            p95ms:g[Math.floor(g.length*.95)],canvas:[document.querySelector('canvas').width,document.querySelector('canvas').height],
            completionP95ms:done[Math.floor(done.length*.95)],maxOutstanding,
            notice:document.querySelector('#notice').textContent,
            clock:JSON.parse(document.querySelector('canvas').dataset.clock),
            frameDelivery:document.querySelector('canvas').dataset.frameDelivery};
        }""")
        assert metrics["maxOutstanding"] <= 2, metrics
        # Do not convert a GPU queue-latency result into a phone FPS claim.
        assert math.isfinite(metrics["completionP95ms"]), metrics
        clock = metrics["clock"]
        assert abs(clock["wallSeconds"] - clock["simulatedSeconds"] - clock["discardedSeconds"]) < .003, metrics
        assert not metrics["notice"], metrics
        p.screenshot(path=str(out / "touch-live.png"))
        results["desktop_gpu_phone_viewport"] = metrics
        p.touchscreen.tap(190, 420)
        p.touchscreen.tap(190, 420)
        p.screenshot(path=str(out / "refill-touch.png"))
        assert "WebGPU" not in p.locator("#notice").inner_text()
        assert p.evaluate("innerWidth===document.documentElement.scrollWidth")
        cdp.detach()
        print("Actual callback/queue timing recorded", metrics, flush=True)

    with browser.new_context(viewport={"width": 390, "height": 844}) as context:
        p = context.new_page()
        p.goto("about:blank")
        p.evaluate("""window.blankTimes=[];function frame(t){blankTimes.push(t);requestAnimationFrame(frame)}requestAnimationFrame(frame)""")
        p.wait_for_function("blankTimes.length>=30", timeout=15000)
        results["blank_page_same_host_fps"] = p.evaluate(
            "1000*(blankTimes.length-1)/(blankTimes.at(-1)-blankTimes[0])")

    with browser.new_context(viewport={"width": 390, "height": 844}) as context:
        p = context.new_page()
        p.add_init_script("Object.defineProperty(navigator,'gpu',{value:undefined})")
        p.goto(url)
        p.wait_for_function("document.querySelector('#notice').textContent.includes('WebGPU')")
        assert p.url.rstrip("/") == url.rstrip("/")
        assert p.locator("#notice a").inner_text() == "Open the CPU baseline"
        results["unsupported"] = "Explicit message and baseline link; no redirect or fake GPU success."

(out / "checks.json").write_text(json.dumps(results, indent=2))
print(json.dumps({"functional_checks": "passed", "phone_performance": "unverified",
                  "evidence": str(out), "timing": results["desktop_gpu_phone_viewport"]}, indent=2))
