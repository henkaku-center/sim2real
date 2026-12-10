# Three-axis shake, breakup and foam — 10 December 2026

Requested behavior: use the accelerometer more thoroughly, with liquid breaking
up and foaming when the cup is shaken vigorously. This extends only the live
`/cup/gpu/` route. The public default CPU cup, the sealed particle comparisons,
original CAD, shared `gravity.mjs`, and existing PWA cache are unchanged.
The GPU page's release query propagates to its app, motion module and shaders,
so a returning phone cannot mix the old uniform layout with the new shaders.

[Live shake view](https://staging.gszep.com/cup/gpu/?rev=shake-20261210-1).

## Input → GPU → image

`gpu/motion.mjs` reuses the original gesture/permission handler. It separately
reads all three axes of `DeviceMotionEvent.acceleration` (m/s², gravity excluded).
When available, `accelerationIncludingGravity - acceleration` provides the
gravity direction. Screen rotation, camera orbit and cup tilt transform both
signals into the same cup frame. Translation is not added twice through the old
helper, nor clipped to its old 1g/axis range. Input is bounded at 6g/axis.

A 250 ms high-pass filter separates varying acceleration from a sustained force.
A bounded local sample window integrates mean acceleration and squared
high-frequency acceleration between draws. Opposite pushes can cancel mean
force without cancelling shake energy. It retains a 60 Hz input trace at a 6 Hz
draw cadence; it does not manufacture missing sensor samples. An event is held
for at most 100 ms. Stale/missing linear readings stop supplying agitation;
gravity-only tilt is not falsely called shaking. No sensor data is uploaded.
JavaScript performs input conditioning and command submission, not fluid solving.
Squared acceleration is an agitation proxy here, not energy measured in joules.

WGSL updates turbulence, four surface modes, choppy surface detail, foam coverage
and up to 64 volume-carrying spray parcels. Agitation starts between 0.45 and
1.6g high-pass RMS. Foam has memory and a 0.2/s decay term: it remains after
motion stops, then disappears. These are visual-model parameters, not measured
coffee/beer aeration thresholds.

The spray is actual GPU position/velocity/volume state, not a prerecorded effect
or a texture pretending to be particles. Water is debited from the reservoir
when a parcel leaves the surface and returned on re-entry. Original cup walls
and lid contain it. Unresolved wall films return after two seconds rather than
silently deleting water. At every step:

`reservoir + folded tube + airborne water + discharged water = 200 mL`

Foam coverage represents entrained air and does not create another water
inventory. Its cream-colored bubble-film material is attached to the simulated
surface. The folded straw and rate-driven outlet remain visible and functional
while foam is present. Double tap / R also clears foam and spray when refilling.
Normal UI remains text-free. Unavailable linear acceleration and slow delivery
are exposed through diagnostics/accessibility; unsupported GPU still has the
explicit CPU-baseline link, never a silent fallback.

This is a reduced-order breakup/whitewater model, **not** 3D Navier–Stokes,
resolved gas pressure/coalescence, calibrated foaming chemistry, or proven
physical-device performance. The outlet remains the existing quasi-steady jet.

## Validation

- `node --test tests/cup-motion.test.mjs tests/cup-flow.test.mjs`: 12 passed.
  The squared-acceleration integral agrees across 6/60 Hz window consumption; all axes,
  rotation, stale data, invalid readings and sustained-force rejection are tested.
- `tests/cup-foam-check.py`: synthetic DOM motion events pass through the real
  production adapter and real non-fallback Intel Gen-9 GPU. Still, tilt-only,
  gentle and vigorous-total-but-missing-linear controls produce **zero foam and
  zero spray**. Vigorous shaking on each individual axis produces both.
- With a 60 Hz synthetic sensor trace consumed at 6 Hz: peak foam coverage
  0.9599, peak airborne water 0.2984 mL. Coverage is 0.5606 three simulated
  seconds after shaking stops, and 0.00377 after 28 seconds. All 309 emitted
  parcels have returned by the first rest checkpoint. Inventory tolerance is
  0.00025 mL. These are model results, not measured beverage quantities.
- A frozen-state spray-pass ablation changes 375 pixels, verifying that GPU
  parcel state reaches the actual renderer. Persistent foam creates 2,073 new
  cream-colored pixels relative to the settled control. Screenshots were also
  inspected. Foamy liquid still discharges through the straw (5.148 mL in the
  declared one-second tilt test).
- `tests/cup-gpu-check.py` also passes: original hydraulic rates, 6/60 Hz wall-time
  accounting, refill, suspension, touch, sensor wiring and GPU-failure path.
- A separate live timer-fed synthetic shake, not fixed-time stepping, delivered
  41 sensor events on this loaded desktop during the nominal four-second trace.
  It measured 5.95 submitted frames/s and 7.5 ms p95 queue completion, with two
  submissions maximum and no discarded simulation time. Browser callback
  delivery on this host remains slow; queue completion is not a GPU timestamp.
  The deployed repeat measured 7.14 frames/s and 65.6 ms p95 completion, with
  40 delivered sensor events. The variable host timings are recorded, not a
  mobile real-time pass.

**Physical phone and its shake-intensity calibration are unverified.** A phone
must grant motion access and supply gravity-separated linear acceleration.
Without that signal, tilt/drag still work but the app deliberately does not
invent shaking or foam from orientation alone.

Generated screenshots/full numerical records are in ignored
`tests/artifacts/cup-foam-final/` and `tests/artifacts/cup-foam-regression/`.
The [checked-in deployment receipt](CUP-FOAM-checks.json) records served hashes
and the outside check.
Tests use existing system Chrome / Playwright, Node 24.24.0 and Python 3.12.13;
no new library, service, schedule or sensor permission UI was added.

## Primary sources checked

- [W3C Device Orientation and Motion](https://www.w3.org/TR/orientation-event/):
  gravity-excluded acceleration, units, device-fixed axes, secure-context and
  gesture permissions. Input may be unavailable; orientation is not translation.
- [WebKit WebCoreMotionManager](https://github.com/WebKit/WebKit/blob/main/Source/WebCore/platform/ios/WebCoreMotionManager.mm)
  and `DeviceMotionClientIOS.mm`: browser propagation of Core Motion user and
  gravity acceleration. The existing Apple sign convention is retained, not
  claimed validated on Grisha's phone.
