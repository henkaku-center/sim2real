# Live folded-straw GPU view — 10 December 2026

The later [three-axis shake and foam extension](CUP-FOAM.md) records the current
GPU route and its deployment evidence. This note retains the original straw
implementation and clock-review history.

## What was missing

The straw was **not removed from `/cup/`**. HTTP inspection on 10 December found
the original `flow.mjs` / `view.mjs` page there. Its `cup.json`, the current source
and the first folded-cup commit `e20e3b0` have identical SHA-256:
`58f9c234c730ea23da8f68aae01aa5f4f7f66bf24340cede990e24e555eb321a`.
The two newer `/cup/particles/#smooth` and `#baffle` views are sealed-vessel
experiments, not replacements containing a mouthpiece. Their public app matched
`edbcb62`. The nightly matched comparison is recorded, not live; it is untouched.

The new isolated route is [staging.gszep.com/cup/gpu/](https://staging.gszep.com/cup/gpu/).
The original default, particle experiments
and service-worker cache are unchanged. This route is deliberately not an
automatic default replacement before the requested physical-phone check.

## Implementation and scope

`web/public/cup/gpu/` uses the original CAD centerline and dimensions: 95 mm cup,
3 mm outer / 2.4 mm bore radii, the two folded returns, and the outlet at 112 mm.
The renderer shows the tube as a cutaway overlay so the fold cannot disappear
behind the liquid. The colored tube front is the computed inventory boundary.
The outlet curve is a quasi-steady ballistic visualization of the computed rate,
not a recording or a second unaccounted reservoir. It does not retain detached
parcels after discharge stops or resolve rapid cup-motion effects on the jet.

Evolving fluid state is in GPU storage: two bulk slosh modes,
four damped surface modes, reservoir volume, tube-front distance, discharged
volume and rate, plus the later foam state and spray-parcel buffer.
A WGSL compute kernel advances fixed 2 ms steps. Gravity at the
50 mm/unit scale is **196.2 units/s²**, not 19.62. JavaScript supplies touch,
sensor input, camera easing, frame budgets and immutable CAD vertices; it does
not integrate fluid state. Only the explicit `?test` harness copies diagnostic
state back, without feeding that copy into the simulation.

A second compute kernel prepares a geometry-only hydrostatic lookup in parallel:
65 inclinations × 129 inventory levels, 48 axial quadrature rings, 17 inversion
iterations. This avoids a serial per-step inversion on mobile. Bilinear lookup
and the four surface modes are approximations, not a 3D pressure/free-boundary
solve. Surface displacement is not a volume-exact mesh reconstruction.
Reservoir + tube + airborne spray + discharged inventory is conserved separately.

The inherited hydraulic approximation uses a discharge coefficient of 0.5.
A dry intake returns the tube inventory to the cup; air slugs, viscous tube
inertia, lid leakage, entrainment and calibrated beverage properties are not
resolved. The dry horizontal fold blocks an initially empty tube. Letting the
upright cup fill its folded section, then tipping right, produces discharge.
This causal difference is tested, not replaced by decorative looping flow.

Damping is integrated continuously. There is no forced sleep, velocity-zero
event or animated surface blend hiding unsettled state. Pixel ratio adapts within
a bounded range, with at most two GPU submissions outstanding. Catch-up is capped
at 250 ms (125 fixed steps), separately from hidden-tab suspension. At 6 Hz the
solver therefore keeps wall time rather than advancing only 48 ms per callback.
Longer stalls can still discard time: active wall, simulated and discarded
seconds are exposed in `canvas.dataset.clock`. Slow callback delivery is reported
in diagnostics and the canvas accessible label, not permanent visible text.
That live clock counts submitted fixed steps; the numerical replay separately
waits for GPU completion and checks the state buffer's elapsed simulation time.
Unsupported WebGPU gets an explicit CPU-baseline link, never silent substitution.
Drag/tilt controls are unchanged in spirit; double tap or R refills.

## Checks and evidence limits

Run the existing baseline tests with `node --test tests/cup-flow.test.mjs`.
The standalone `tests/cup-gpu-check.py` uses installed Playwright/system Chrome
in fresh owned contexts. It checks real non-fallback Intel Gen-9 GPU execution,
finite state, conserved inventory, dry-fold blocking, upright-then-tip flow,
30/60/120 Hz input schedules, bore-area/rate scaling, damping back to rest,
synthetic orientation wiring, native CDP touch events, and unsupported-GPU UI.
It records submitted-frame intervals and queue-completion latency separately.
It also measures requestAnimationFrame on a blank page on the same host.
The actual frame function is replayed at 6 and 60 Hz for four wall seconds,
checking four simulated seconds and equal constant-input discharge, with no
discarded time. Double-tap refill now asserts restored inventory and zero
discharge, rather than relying on a screenshot. A zero-substep tilted reset
checks its initial equilibrium normal and inventory-derived level.
Synthetic visibility events also verify that a 100-second suspension is not
counted as active simulation time when RAF stops entirely.
The numerical harness uses `--enable-unsafe-webgpu --enable-gpu`. A separate
final HTTPS smoke check also passed in system Chrome 158.0.8127.108 **without**
either flag. Neither is evidence about an arbitrary phone browser.

Initial local check: 25–27 mL discharge over four seconds at 90° with a primed
tube, matching the old CPU model's ~25.75 mL. All three input schedules produced
25.7498808 mL. Halving the bore radius gives approximately one quarter of the
initial rate (ratio 3.96689); doubling effective gravity gives the expected
square-root rate ratio (1.41321). Zero effective gravity remains finite.
Conserved total tolerance is
0.00025 mL. Surface and slosh state decays below the numerical test threshold
without an imposed settle event.

**No physical phone has been tested.** Tool discovery found no authorized
remote-phone browser capability. The desktop host delivers roughly 6 callbacks/s
even on a blank page. The initial local actual-GPU run measured 5.64 submitted
frames/s versus 6.17 on a blank page, with 15.6 ms p95 queue-completion latency.
Earlier runs measured 6.41 / 3.4 ms and 6.28 / 29.6 ms respectively; the latter
overlapped a site build. This is a loaded host, not a controlled phone benchmark.
Queue completion includes host notification
latency and is not a GPU timestamp measurement or a phone FPS result.
After review, the 250 ms catch-up run measured 5.95 submitted frames/s, 27.5 ms
p95 queue completion, **9.082 simulated seconds over 9.083067 active wall
seconds, with zero discarded time**. This fixes simulation-clock slowdown,
not the host's coarse display cadence. The previous 6 FPS particle-path observation alone therefore does not isolate
particle-solver cost. This finding does not establish real-time mobile behavior.

One harness run stalled with its browser already gone; its owned Python/driver
processes were terminated. Subsequent GPU advances have bounded 15 s diagnostics.
An early test's 30 FPS assumption failed and was replaced by an honest host/blank
timing comparison, not a real-time pass. No software GPU adapter is accepted.
A later loaded-host run exceeded the harness's arbitrary 50 ms queue-latency
threshold (53.1 ms p95). Timing is now recorded separately from functional
assertions; it is not relabeled as a performance pass. The clock-accounting
assertion checks wall time = simulated time + explicitly discarded time,
within one fixed step of remainder.

The remaining acceptance check is on the intended phone: open the live route,
allow motion on a tap, tip right until liquid exits, return upright, and confirm
responsive movement, visible folds/outlet and settling without stutter.
Low FPS is not the same as slow simulation time.

## Read-only review corrections

The existing cup owner identified the 48 ms catch-up cap, visible performance
message and missing numerical double-tap assertion. These were corrected and
rechecked. The initial-normal/reset concern was already fixed in `887a7ac`.
The quasi-steady outlet limitation remains explicit. No physical-phone result
or production approval is inferred from the review.

## Deployment

The isolated route is deployed through the blog's existing staging workflow.
No blog `main` merge, default cup replacement, particle edit or recorded-artifact
edit is included. A separate Tailnet static preview was verified as well;
existing routes were preserved. Fresh browser contexts verified HTTPS, assets,
non-fallback GPU execution, live discharge and touch/keyboard interactions.

Raw numerical receipts and screenshots are retained under
`tests/artifacts/cup-gpu-2026-12-10-final/`,
`tests/artifacts/cup-gpu-review-fixes-2026-12-10/` and
`tests/artifacts/cup-gpu-deployment-2026-12-10/` (ignored generated artifacts).
The [checked-in JSON receipt](CUP-GPU-STRAW-checks.json) records the final
source/deployment verification (10 December JST; its machine timestamp is UTC).
Validation used Node 24.24.0, Python 3.12.13 and installed system Chrome.
The blog build passed; its existing two i18n structure warnings were not changed.

## Trade-off

The original CPU height field remains a useful lightweight baseline; the sealed
particle solver cannot represent this outlet without substantial boundary and
mass-transfer changes. The scoped alternative is a GPU-resident reduced-order
model, not pretending that the sealed particle solver gained physical tube CFD.
The API resource/pass ordering follows the primary
[WebGPU specification](https://www.w3.org/TR/webgpu/#programming-model),
checked 10 December 2026. No new library, browser service or scheduling rule
was introduced.
