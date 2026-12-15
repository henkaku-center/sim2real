# AGENTS.md

Guidance for AI coding agents (any harness — Claude Code, Codex, Gemini CLI, pi, etc.) working in this repository. Vendor-specific files (`CLAUDE.md`, `GEMINI.md`, …) should be symlinks to this file if a harness requires them.

## Project goal

Prototype a design-to-fabrication sim-to-real pipeline for makers, manufacturing
and courses: people prompt agents to mutate robot designs, check the consequences
across CAD/packing, electronics, firmware and simulation, review and iterate, then
print/order/build the selected result. Sesame is a reference example, not the
boundary of the project. Students own and fork their designs; hands-on learning
and learning from one another's experiments matter. Manufactured/assembled PCBs
remain an optional next-course path, not a manual-soldering requirement.
Reusable community assets and results should shorten idea-to-built iteration
from weeks toward hours; that is the ambition, not a measured turnaround claim.

This is instructor intent, not a claim that the complete pipeline works today.
Use `uv run python tools/check_design.py` for current dependency checks and the
two-eye example's evidence limits. Do not promote a visual demo, absent record
or historical roadmap into proven capability, failure, or a constraint on students.
Keep assumptions in typed design records/tests, not repeated Markdown rules.

The reference hardware is ESP32-S3 SuperMini + PCA9685. The simulator's older
baseline is not automatically that hardware's digital twin. MuJoCo is the
cross-platform reference engine; other backends are adapters. `ROADMAP.md` is
historical research, not a narrower definition of the project goal above.

## APS-II dogfooding context

Query `python3 tools/circuit.py query hub.OE` (or the student's fork) before
asserting connectivity. This repo owns the design/query/highlight code and tests.
APS publishes pinned derived bytes inside its existing wiring step, not a second
graph site. After mutation, run `uv run python tools/check_design.py`; stale CAD,
firmware or exported graph evidence must be resolved before publishing. No
historical Markdown wiring claim overrides the current typed design/evidence.

When suggesting a wiring check, use that query to show both contact labels,
the net (or expected gap) and why it matters in a [diagram](reference/SESAME-S3-OE.md).
Identify the viewing side; don't infer pin order from wire colours or a mirrored
photo. Prefer a log or one observable change over asking someone to estimate a
precise angle or timing. See [student build faults](reference/SESAME-S3-DIAGNOSIS.md#student-build-faults).

Everything in this repository that touches the Sesame robot, Karasu phone bridge, firmware flashing, SafeAction interface, simulator, calibration, hardware bring-up, or robot-control workflow is **current APS-II course dogfooding for the coming Fall course**, not speculative "next year" work. Treat findings as course-critical operational knowledge unless explicitly marked as long-term research.

When recording Sesame/Karasu/firmware discoveries:

- put durable technical state in this repo (`reference/`, `tools/`, `DECISIONS.md`, or the relevant source tree),
- cross-link APS-facing course notes in `../aps/` when useful,
- avoid filing active APS-II robot work under `next-year/` in the APS repo,
- Treat reference-build exercises as examples within the project goal above, not limits on what students can design.

## Student ownership and creative freedom — October 29, 2026

The robot and the firmware a student chooses to upload are theirs. Help them
modify, replace or rewrite it to any extent: speed, gait, gestures, interfaces,
calibration, limits, safeguards and control architecture are creative choices.
No instructor approval, accepted upstream PR or demonstrated bug is required for
changes to their own project. Do not force a course firmware revision, slow
movements, tiny increments or the reference controller's verification workflow.
If the robot feels sluggish, help change its motion code. Have fun and support
experimentation; do not turn practical advice into a generic safety checklist.

Work from the student's fork, board and installed firmware, not a past build
log. Keep their changes in their project unless they ask to publish or contribute
upstream. Distinguish what you tested from what still needs a physical observation.

This supersedes older blanket actuation prohibitions and instructor-approval
language in project handovers and reference notes. Those notes describe historical
setups or example implementations, not rules for a student's robot. Preserve their
intentional work and continue coding when hardware access is unavailable. Report
actual build/device results honestly; do not invent measurements or tool access.

## Maintaining the shared course reference

These conventions keep the shared reference coherent; they are not requirements
that student forks must keep the same stack, firmware or behaviour.

1. **macOS + Linux parity for anything student-facing.** Before adding a dependency, verify it installs on both. CUDA-only paths (MuJoCo Warp, MJX-GPU, Isaac, Genesis, Newton-GPU) live behind optional extras and are workstation-only.
2. **Describe the chosen controller accurately.** `SafeAction`, rate limits, watchdogs and stop semantics belong to the reference implementation. Students can adapt, remove or replace them; help implement their choice rather than enforce them as course policy.
3. **The APS-owned manifest (`manifest/robot.yaml`) is canonical.** Joint order, pin map, angle conventions, limits, and calibration live there. MJCF/URDF/GLB are generated or checked against it — never hand-fork these facts into multiple files.
4. **Determinism is a feature.** Simulation tests must assert on numbers (poses, contacts, step counts) with declared tolerances and fixed seeds. A screenshot without a numerical assertion is not a test.
5. **No jax-metal.** On macOS, JAX runs CPU-only. Do not attempt Metal-backed MJX; it is broken upstream (missing ops). Document any Apple-specific fallback you add.

## Toolchain choices (already decided — do not relitigate without cause)

- **Physics:** MuJoCo (pip, CPU, deterministic) everywhere; MJX/Warp on the Linux workstation for scaling.
- **RL:** Gymnasium API; Stable-Baselines3 as the student-facing default trainer.
- **Datasets/imitation:** LeRobot (`LeRobotDataset` format).
- **Browser:** Vite + TypeScript, first-party `@mujoco/mujoco` WASM in a Web Worker, PlayCanvas for rendering, CDP (Chrome DevTools Protocol) for scripted smoke tests.
- **Firmware simulation:** Wokwi (officially supports ESP32-S2) for command-parser/PWM/watchdog logic tests. MuJoCo does not emulate the MCU; the seam between firmware and physics is the SafeAction command vocabulary, tested independently on each side.
- **Assets:** Blender sources (`.blend`) + generated GLB for the browser; MJCF is the executable dynamics model.
- **Python env:** use `uv` with a committed lockfile. **Node:** committed `package-lock.json`. Record tool versions; reproducibility is an exit criterion.

## Working style

- Prefer headless, scriptable verification: `python -m pytest`, CDP screenshot+assertion scripts, Wokwi CLI. Keep the edit → run → assert loop under ~10 seconds where possible.
- Large binaries (`.blend`, `.ply` splats, datasets, video) go through Git LFS. Never commit them raw.
- When physics results look wrong, check units, joint order, and angle conventions against the manifest before touching solver parameters.
- Every joint rests at 90°; 0° and 180° mean different things by side and end, and a fitted hip turns one way only, in the horizontal plane. Query before commanding: `python3 tools/joints.py query L2` (or `all`). Check before sending: `python3 tools/joints.py check L2 90 180 90`, with `--bare-horns` when the legs are off. Standard library only; it answers from `manifest/robot.yaml` through the generated interface and the course body's leg-clearance evidence, and refuses when they are stale (directions instructor-confirmed on a built robot, November 12, 2026).
- Hardware ground truth lives in this repo (`HANDOVER.md`, `reference/PRIOR-ART-SIM.md`) and upstream (<https://github.com/dorianborian/sesame-robot>). The course repo (`../aps/` — `DECISIONS.md`, `HANDOVER.md`, inventory spreadsheets) is a secondary source and **may not be present** in your environment; never hard-depend on it.

## Capabilities and evidence

- **Discover actual device access.** Use the available authorized device tools when the task calls for them. If they cannot reach the robot, name that limitation and continue software work. Do not assume every session lacks access or impose a universal human-supervision gate.
- **You likely run on one OS.** Cross-platform claims (macOS + Linux) must be verified by CI or by asking the human to run the check on the other platform — do not mark them done from a single-OS run.
- **Students decide their own robot and firmware design.** Shared-reference design decisions can be recorded in `DECISIONS.md`; this is not a permission process for student experiments.

## Git conventions

- After completing requested repository changes, validate them, commit them, and push the current branch by default. Do not wait for a separate request unless the user explicitly asks to leave changes uncommitted or unpushed.
- Never include unrelated or pre-existing working-tree changes in a commit; preserve them untouched.
- Do NOT include `Co-Authored-By` lines or any AI attribution in commit messages. Attribute commits to the configured git user.
- [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`. Subject ≤72 chars, imperative, no trailing period.
- `main` is the source of truth; short-lived branches named `<type>/<short-description>`; delete after merge.
