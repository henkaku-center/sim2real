# Servo load, stalled motion and heating — December 2, 2026

## Why this exists

Grisha reported that heavier student robots did not reach their standing pose:
the servos kept trying, heated up, and softened/melted the printed leg casts.
This is an instructor observation, not a measured current/temperature dataset.
It is a concrete topic for the [December 15 retrospective](https://github.com/henkaku-center/sim2real/issues/48).

The repository already had nominal 0.176 N·m position-actuator caps. The new
**shared servo profile** uses the existing rigid-body course twin and MuJoCo's built-in
finite-voltage DC motor instead of assuming the old passive joint damper is a
complete servo model. It exposes failed motion and sustained effort explicitly.
It does not alter the robot firmware or impose limits on students' own designs.

## Use

```sh
# Existing live browser simulator: use its normal robot and load controls.
(cd web && npm run dev)
# Open / on that server.

# Native live rigid-body simulation; use mjpython for the viewer on macOS.
uv run mjpython sim/view.py --payload-kg 0.3 --strength 0.2
# Linux: uv run python sim/view.py ...

# Deterministic rest → stand experiment, JSON trajectory and per-joint metrics.
uv run python -m sim.servo_load --payload-kg 0.3 --strength 0.2 --output load.json
# Keep nominal torque; compare only mass or modelled supply voltage.
uv run python -m sim.servo_load --payload-kg 0.6 --voltage 4.8 --output nominal.json

# Optional supporting evidence: rebuild the recorded load-study replay.
uv run python tools/export_servo_load_demo.py
# Replay lives at /servo-load/; the existing live simulator remains at /.
```

The existing browser simulator now applies this profile in its normal MuJoCo
worker and adds payload/voltage/strength controls to its existing panel. Its
geometry and renderer remain the existing assets. Native `sim/view.py` also uses
the finite-voltage profile by default; `--servo-load` remains a compatibility
flag, and `--legacy-servos` explicitly selects the original reference actuators.
The separate `/servo-load/` page remains a supporting replay, not the product
entry point. APS imports the same committed profile/helper into its existing
showcase; its GPU adapter remains an approximation, not a MuJoCo implementation.
Base MJCF/dynamics records and existing system-identification work are preserved.

`--payload-position-m X Y Z` is a torso-local point-mass location; default
`0 0 0.06`. Total mass, centre of mass and inertia are updated by the parallel
axis theorem. This models an attached weight, not additional collision geometry.
Change the design's actual mass/shape records when modeling a real custom shell.

## Comparing added mass

[Kappa](../retrospectives/2026-12-shohei81.md) reported about 120 g of head parts,
feet stalling short of vertical and a melted leg. Slowing the stand made the
stall worse on that build. [Chimera](../retrospectives/2026-12-kamadooma.md)
tipped backward with its first abdomen; a smaller, lighter print helped.

To explore a design, compare the same simulated stand with and without a load.
This example uses the **reference body** and an **assumed** position in metres,
not a reconstruction of either robot. Substitute your part's mass and centre
relative to the torso to explore a different placement.

```sh
uv run python -m sim.servo_load --payload-kg 0 --output baseline.json
uv run python -m sim.servo_load --payload-kg 0.12 --payload-position-m 0 0 0.06 --output loaded.json
```

Compare `final.error_deg` and `max_consecutive_blocked_s` in `joint_order`.
These are simulated position errors and near-stall durations, not a safe payload
limit, a supply test or a prediction of when a printed part will soften.

## Mechanical model

`manifest/robot.yaml` remains the source of nominal stall torque and no-load
speed; `manifest/twin.yaml` owns position gain. `manifest/servo-load.yaml` declares
the shared load profile, reference voltage and diagnostic thresholds.

- Nominal reference: 0.176 N·m and 60°/0.10 s at 4.8 V. These are not measured
  ratings of the actual units used in class.
- MuJoCo 3.10 `dcmotor`, position input, finite controller drive voltage and
  explicit symmetric torque clamp. The existing N·m/rad gain is converted to
  V/rad for this pinned API. Later MuJoCo documentation has different input/gain
  semantics; do not copy it into 3.10 without testing.
- Motor back-EMF produces the nominal declining torque/speed line. The old
  torque/speed joint damping is removed in this mode to avoid counting it twice.
  Unidentified mechanical damping is zero in this profile, not a measurement.
- The supply-voltage and strength controls are scenario assumptions. Lower
  voltage reduces modelled stall torque and no-load speed; strength scales
  torque. They are not claims that a real servo supports arbitrary voltages.
- `implicitfast` integrates velocity-dependent actuator forces. The initial
  Euler experiment was unstable on small link inertias; it is not retained.
- Positive and negative actuator torque, including backdriving, are capped.
  The stall-based clamp is **not** a measured continuous-duty rating.

The force equivalent depends on pose: for a vertical force at a paw,
`moment_arm = |axis · ((paw − hinge) × vertical)|`, and the isolated hinge
equivalent is `torque_limit / moment_arm`. Near zero moment arm it is reported
as unavailable, not infinite carrying capacity. Whole-robot support depends on
contacts, friction, mass distribution, balance and structural strength. The
path into standing can be harder than holding an exactly aligned final pose.

## What is measured in a simulated run

Each joint reports applied torque, fraction of the modelled limit, target error,
speed, near-stall duration, longest near-stall episode and integrated squared
normalised effort. Near-stall means ≥90% effort, ≥5° unmet target and ≤5°/s speed;
these are diagnostic thresholds, not automatic firmware stop requirements.

`∫(torque / torque_limit)² dt` is a **relative effort/heating proxy**, in seconds.
It stays positive while a stalled motor is trying, even when mechanical power
is near zero. It is not joules, current, winding/case temperature, print temperature
or time until softening. Normalisation also means it is not an absolute heating
comparison across different servo/voltage/strength profiles.

The DC electrical parameters inferred from torque and speed are an effective
curve fit, not measured winding resistance or gear efficiency. MuJoCo's thermal
model exists, but enabling it with guessed constants would manufacture a melting
prediction. Actual current/torque calibration, losses, case-to-cast heat transfer,
cooling, printed material and fabrication settings are still missing. Existing
observations are useful; nobody needs to reproduce a melting event to contribute.

## Evidence and limitations

Numerical tests verify torque/speed endpoints, voltage/strength effects,
backdrive clipping, persistent overload with almost no motion, combined payload
mass/COM/inertia, and pose-dependent force units. The same nominally weak
stress-test servo profile reaches standing at reference mass but stays about
81° short at the foot joints with an added 300 g, accumulating near-stall time.
The 20% strength value is deliberately a hypothetical stress test, **not** an
estimate of the students' servo quality.

At nominal strength this reference geometry can stand with an added 600 g.
That result does not disprove the reported hardware failure. Binding, voltage
sag, damaged units, different geometry, mass distribution and unmeasured servo
parameters remain possible contributors. Calibration should explain discrepancies
rather than silently tuning a constant until one animation matches.

## Primary references checked December 2

- [TowerPro MG90S specification](https://www.towerpro.com.tw/product/mg90s-3/):
  nominal torque/speed reference. Its listed temperature range is not a printed
  cast melting threshold.
- [MuJoCo 3.10 DC-motor actuator](https://mujoco.readthedocs.io/en/3.10.0/XMLreference.html#actuator-dcmotor):
  nominal motor curve, finite voltage, torque saturation and optional thermal model.
- [MuJoCo 3.10 integration](https://mujoco.readthedocs.io/en/3.10.0/computation/index.html#numerical-integration):
  implicit integration for velocity-dependent forces.


## Shared asset integration

`tools/export_servo_profile.py` generates `web/src/servo-profile.mjs` from the
canonical manifests, with source hashes; `--check` detects drift. The existing
web worker uses `servo-physics.mjs` for actuator XML, payload inertia and effort
telemetry. Browser/native parity tests compare the same existing upstream-body
asset after the same servo conversion, including a loaded weak-servo scenario.
No new simulator or second scene was added.

APS publishes those exact committed modules using `scripts/import_servo_physics.py`
in that repository, with a pinned revision/hash receipt. Its existing MuJoCo
worker uses the DC actuator directly. Its existing GPU solver bounds combined
motor/back-EMF impulse and uses the same nominal torque/speed/diagnostic values;
this approximate solver is tested separately and is not numerically equivalent
to MuJoCo. Full off-centre payload inertia uses the existing MuJoCo fallback.
Raw baseline MJCF remains available for legacy calibration/regression consumers;
`sim.motions.play_native(..., servo_load=True)` selects the shared physical model.
