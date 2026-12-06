# Nominal dynamics for source-linked design packs

`tools/export_atlas_dynamics.py` adapts an attributed millimetre render pack to
the existing MuJoCo model and shared finite-voltage servo implementation. It
imports `sim.servo_load` and reads the canonical manifests; it does not implement
a second motor model or change reference calibration.

```sh
uv run python tools/export_atlas_dynamics.py <pack-directory> <parameters.json> \
  --output <output-directory>
```

The pack has an explicit rigid-body tree, axes, bind origins and body-local
geometry. Scenario parameters must provide a positive `massesKg` entry for every
body. `fixedBodies` names props or deliberately locked passive hinges. A cup
does not become a motor simply because it is a separately editable body.
Optional `voltage`, `strength`, `comMm`, `inertiaKgM2` and `jointLimitsRad` describe scenarios;
none is a measured value unless supported by a corresponding source record.
COM coordinates are body-local millimetres, not world coordinates. Missing active
joint scales are restored to one and listed in `restoredUnitScales`; existing
signed scales are preserved. Fixed bodies remain named bodies in serialized XML.

Outputs:
- `physics.xml`: self-contained MuJoCo 3.10 model, including shared DC servos.
- `physics.json`: body/actuator identities, hashes of input geometry, reference
  manifests and generator, supplied mass assumptions, and numerical smoke evidence.

Convex floor-contact proxies are extracted from the actual geometry using support
vertices in 26 directions. These sampled hulls are not conservative envelopes:
they can omit unsampled extrema, bridge holes and recesses, and misplace contacts.
Flexible wires and optical face pixels do not become rigid contact surfaces. Self-contact
is deliberately absent: a convex shell envelope cannot certify internal clearance.
Inertia is estimated from each
body's bounding box; supplied COM overrides are explicit, body-local millimetres.
These box tensors are centered at the supplied COM: they are an approximation,
not a recovered mass distribution. A remote light ornament must not relocate
the entire body's COM to the combined visual bounding-box center.

Optional `massContributions` partitions each body's mass into entries with
`massKg`, body-local `comMm`, and positive `sizeMm`. The exporter uses a uniform
box for each entry, mass-weights their centers, and applies the parallel-axis
theorem. Contributions must sum to the declared body mass and cannot be combined
with COM or inertia overrides. Full `inertiaKgM2` overrides use
`[xx, yy, zz, xy, xz, yz]` about the COM in body axes; positive eigenvalues and
the principal-moment triangle inequality are required. `massProperties` records
the effective COM, principal moments, orientation and estimate basis.

Joint ranges default to ±π unless supplied; they are scenario bounds, not
hardware calibration. Missing active scales are restored to unit scale in the
output rig and listed in `restoredUnitScales`; input snapshots are not rewritten.
Fixed bodies retain names, transforms and masses after compilation, but have no
hinge DOF or actuator. This is a locked-hinge scenario, not passive-hinge dynamics.

The exporter checks finite response and the shared torque envelope during a
four-second stand-target scenario. A run may sag, tip or miss a target; passing
the numerical check is not “this robot stands.” A different mass/voltage assumption
can change the result. Supply sag, temperature, printed-part softening and actual
sensor behavior remain outside this model.

Validation checks the **serialized XML** with native MuJoCo, rejects solver
warnings/nonfinite states, and checks finite-voltage torque bounds. Explicit
actuator `forcerange` is retained alongside the shared DC motor parameters for
browser telemetry. Geometry SHA-256, position ranges, hierarchy cycles, roots,
origins, axes, scales and mass-record hashes are checked. All mesh vertices are
embedded in XML, with no external asset dependency. Browser/WASM execution is
a separate integration check; native compilation alone does not establish it.

The check rejects MuJoCo warnings as well as nonfinite state, acceleration and
actuator force. It recompiles the serialized XML and records target radians,
step count, maximum contacts, force, error and final state. Target angles ramp
from bind pose over 2.2 seconds. A zero target only tests settling at bind pose,
not deliberate actuation or a gait.

The atlas can load the exported XML through its existing MuJoCo worker and draw
the resulting body poses with the existing guide renderer. Commanded and achieved
motion therefore remain distinct. Source identity and assumptions should travel
with both the model and any evidence derived from it.

## Native evidence, December 7, 2026

Eight private working packs (reference Sesame plus seven variants) were exported
and recompiled with native MuJoCo 3.10.0 on macOS. Each ran 2,000 steps at 2 ms
with finite state and no MuJoCo warnings. No solver, servo, mass or contact tuning
was performed to make a robot stand.
Independent artifact checks verified model/XML/generator hashes, all named bodies
and actuators, fixed-body zero DOFs, complete active scales, ±0.176 N m actuator
ranges, total mass (relative tolerance 1e-5), and bind origins (absolute tolerance
0.2 micrometres). MuJoCo XML serialization rounds numeric fields; effective
`massProperties` are read from the serialized model, while `parameters` preserves
the original scenario inputs.

| Pack | Bodies excluding world | Active joints | Fixed bodies | Peak torque, N m |
|---|---:|---:|---|---:|
| Sesame | 9 | 8 | none | 0.049932 |
| Nobuyuki | 9 | 8 | none | 0.056785 |
| Chimera | 9 | 8 | none | 0.059724 |
| Kappa | 10 | 8 | cup | 0.057145 |
| Shybot | 10 | 9 | none (hand is active) | 0.057045 |
| Disco | 9 | 8 | none | 0.055700 |
| Urashima | 9 | 8 | none | 0.005768 |
| Olo | 15 | 12 | hinge-1, hinge-2 | 0.006099 |

The scenarios use the supplied mass-weighted torso/segment COMs rather than the
full visual bounding-box midpoint. Printed masses use mesh-volume estimates,
nominal PLA density and fill; hardware uses the pinned reference mass record.
Kappa's head/cup, Shybot's extra servo/sensor/paper hand, Disco's 25 g assembly,
Chimera's displays and Olo's clothing/electronics are declared unmeasured scenarios.
Olo has no installed battery in this scenario and its two passive hinges are
locked; neither choice establishes the final robot's configuration. Limb COM
and all pack inertias remain box-equivalent approximations. A corrected COM does
not make a bounding-box inertia an accurate material distribution.

Urashima and Olo have zero default joint deltas: their four-second results are
settling checks, not powered standing/gait validation. The other packs follow
their supplied default pose; Shybot's hand holds its neutral target. Every
actuator has an explicit shared-envelope force range in serialized XML.
Browser/WASM integration and rendered pose checks belong to the consuming atlas;
native compilation alone does not certify that integration, Linux parity,
fitted self-contact, cable behavior, real servo SKU, or final calibration.

Generic synthetic numerical tests cover XML round-trip tolerance, deterministic
replay, signed/missing scales, fixed-body mass and offsets, contact masks,
mass-weighted COM/parallel-axis inertia, and rejection of malformed buffers,
hierarchies, axes, masses, COM and inertia. Private model bytes are not committed.
Input geometry, manifest, generator, reference sources and output XML hashes
travel in each `physics.json`; the pinned reference mass-record hash is checked.
The focused adapter and existing shared servo-load tests passed together:
`python -m pytest tests/test_atlas_dynamics.py tests/test_servo_load.py -q`
(33 tests).
