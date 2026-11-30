# Exhibition few-shot update — November 30

## Interrupted-state recovery hardening

Settings and learned motions now use private synced temporary files, atomic
replacement, directory sync and last-good JSON backups. Startup restores a
missing or truncated primary from its backup, preserving damaged primary bytes
in a private timestamped archive. Memory loading salvages valid records around
damaged lines, repairs missing final separators and preserves damaged originals.
Notes use atomic replacement; appended memory records are synced.

The guest audio callback no longer shadows the microphone worker in `main()`.
This fixes the three-argument microphone startup failure without changing mute
controls, solo settings or firmware.

Local validation: 95 state/mind/agent/ear/STT tests pass. The concurrency test now
requires both model calls to enter a shared barrier before either returns,
instead of including filesystem sync in a 350 ms model-timing assertion. This
checks actual overlap; it is not a new latency measurement. Power-loss tests
simulate damaged files and interrupted replacement, not physical power cuts.

Deployed as Pi `a5a92be` (source `6b3ae8b`), preserving the newer guest-page
colour commit `499973b`. Pi testing exposed another fixture scheduling race:
the scripted speculative answer assumed it ran before the corrected request.
The fixture now explicitly establishes that order (`8f1df17`, Pi `2a6501c`).
Pi validation completed with 94 passes and the previously failing native
renderer test deselected. Both changed concurrency scenarios pass locally.

After restarting `sesame-mind`, the HTTP config endpoint recovered, all 95
saved library entries and the complete saved settings compared equal to their
pre-restart values, and solo remained false. Both JSON backups matched their
primaries with mode 0600. Startup logs contained no traceback or callback
TypeError. Ten temporary full-library writes on the Pi measured 13.8 ms median,
14.8 ms maximum including the backup; this is disk-write timing, not speech or
motion latency. Mind, ear, web, projector and hero services remained active;
both browser debugging endpoints showed their expected exhibition pages.
Tracking remained inactive and voltage flags were historical-only `0x50000`.
No firmware update or new physical motion validation was performed.

Implements the designer-example recommendation in memorist17/sim2real PR #1.
The observed `rise_and_stand_tall` response to "Sesame, stand" was a learned
motion, not proof that firmware misinterpreted a stand command.

- Designer examples come from `manifest/motions.yaml`: bow, wave, pushup, cute,
  shrug. Targets are converted through the manifest into internal-angle offsets
  from stand, including mirrored signs and accumulated partial joint updates.
- These are adapted keyframe examples: 100 ms transitions plus the reference
  waits, split into holds of at most 2000 ms. They are not bit-for-bit firmware
  playback or claims of measured physical stability.
- Prompt guidance gives joint keys equal standing with body axes, distinguishes
  large silhouettes from small tilts, and preserves freedom to invent emotions.
- The interpretation prompt adds gratitude, shy greeting, and no-motion examples.
- A directly requested stand selects the existing firmware stand. Negated
  requests go through interpretation rather than keyword dispatch.
- Existing learned motions, credentials, calibration and solo-play settings
  are preserved. Old learned designs are not rewritten by this update.

Validation: 59 mind/ear tests pass on macOS, including full-amplitude bow targets,
all five examples returning to stand, example duration bounds and stand/negation
dispatch. The first run encountered the existing 350 ms wall-clock concurrency
test boundary (351 ms); the complete focused rerun passed unchanged.

This update is Pi-side Python, not an ESP32 firmware flash. No USB serial device
was detected at preparation time. Installed firmware provenance/settings still
need reconciliation before selecting a replacement firmware image.

## Deployment and recovery

Pi code commit: `70f32ce` (cherry-pick of `a5a9a3e`). An accidental power loss
after deployment emptied 17 recently written Git objects and the three changed
working files. Reconstructed the Pi commit with its original tree, parent,
author and committer metadata; its SHA-1 matched exactly. Restored the empty
objects from hash-verified local copies and the three files from the published
commit. Retained empty objects under `.git/power-loss-empty-20261130`.
`git fsck --full` then reported only the expected dangling fetched source
commit; the working tree was clean. Explicitly synced restored bytes to disk.

On Linux/Pi all 59 assertions passed, but the existing MuJoCo rendering test
left the process exiting 139 during teardown (also with DISPLAY set). The
58-test suite excluding `body_drives_the_simulated_robot` completed with exit 0.
This is not a passing Linux renderer check.

Restarted the mind successfully: active, zero restarts, solo play false; Wi-Fi
controller status reachable. A model-only request for a shy, delighted greeting
produced `shy_paw_greeting`, kind `keys`, 4.9 seconds / 99 frames, with a named
hesitation, paw lift, hold and settle. Converted joint ranges were 12–180 degrees;
this shows joint-key output rather than only small body-axis oscillations, not
physical balance or perceived-quality validation. No generated motion was sent
to hardware. The private result remains in `.sesame-mind/few-shot-check-20261130.json`.

Restored the video and calibrated boundary after reboot. Verified fullscreen
1920×1080 windows on HDMI-A-2 (video playing) and HDMI-A-1 (boundary).

## Body plan, corrections and directions — later on November 30

Observed on the exhibition Pi the same day (speech was recognised correctly in
the first four):

| Heard | What happened |
| --- | --- |
| 右の手でハイタッチをお願いします。 | New motion `right_paw_high_five` moved L3, the front-left foot. The visitor saw the left paw. |
| いや、左の手じゃなくて右の手でハイタッチをお願いします。 | The reflex answered with the same motion again. |
| Do a one eighty degree turn the other way. | The name shortcut played `turn_left` again. |
| Wave with your left paw / Wave with your right paw. | Both played the stock `wave`. |
| Do a bowel. | Read back as "Do a bow." and still answered with the small learned `polite_bow_please`. |
| お問いください。 | The reflex read お試しください; the designer, asked in parallel, guessed お尋ねください. |

Causes, all in `tools/sesame_mind.py`: the designer was never told which joint
is which leg, and the unlabelled stock wave it copied is a left-paw wave; the
reflex compared only names and descriptions; the name shortcut ignored
everything in the sentence except the name.

What changed:

- **Body plan from the manifest.** `anatomy()` writes the designer's joint table
  from `manifest/robot.yaml` (leg, role, stand angle, range), says that left and
  right are the robot's own, and gives the left/right partner of each joint.
  Internal angles mean the same on every leg, so mirroring is a rename
  (`swapped()`), not arithmetic.
- **Which paw a motion raises is computed** (`raised_paw()`), from foot angles:
  the one paw lifted above its hip and clearly above the others. The stock wave
  and point raise the front-left paw; bow, pushup, cute, shrug and the gaits
  raise none.
- **Two waves without a model.** `wave` is the firmware's left-paw wave.
  `wave_right` is the same targets with every joint swapped for its partner,
  streamed as poses at full size. "Wave with your right paw", 右の手を振って and
  the like play it directly; so do 右に回って / "turn right" for `turn_right`.
- **The shortcut only takes plain requests.** A sentence that holds anything
  besides the name, one side and filler words goes to the reflex, which is
  offered the stock motions the sentence mentions and the last exchange. An
  unknown word costs a model call instead of a wrong motion. The offline rules
  reflex cannot interpret, so it keeps the old behaviour.
- **Corrections.** The reflex sees the previous remark and motion and can mark
  the new remark as a correction (`corrects`). The corrected motion is then
  marked `rejected` in `library.json` and never offered again; it is not
  deleted and still plays from its pad. If the reflex picks the same motion
  anyway, a new one is designed instead.
- **Mislabelled motions are not reused.** A learned motion whose name or
  description says one side while its keys raise a paw on the other is left out
  of the reflex's choices. The existing `right_paw_high_five` is caught this
  way without being touched.
- **A design states its paw.** The designer's answer has a `raised_paw` field.
  If its keys raise a different paw, the motion is moved to the stated leg and
  the thought log shows `[front_left → front_right]`.
- **One reading of misheard speech.** If the reflex's reading is a plain stock
  request, the stock motion plays ("Do a bowel." → `bow`). If it asks for a new
  motion, the designer is given the reflex's reading, not the raw text. This
  runs the design after the reflex instead of beside it, only in that case.
- **Prompt facts.** Axes motions play around a crouch (foot +46° against +90°
  in stand) and end by standing up, which is why small ones all read as "crouch,
  wiggle, stand"; the designer is told and pointed at `keys` for named gestures.
  Typed and page-transcribed remarks no longer show "音量 0" to the reflex.
- `library.json` is written through a synced temporary file and a rename.
  A reflex error of any type now falls back instead of ending the think loop.

Nothing in the learned library is rewritten or removed, and no motion type is
disabled. A learned axes gait ("moonwalk") stays reusable; a test covers it.

Validation on macOS: `uv run --group radio pytest tests/test_sesame_mind.py
tests/test_sesame_ear.py -q` → 75 passed. The new tests use the prompts in the
table above. One holds each wave example's raised pose in MuJoCo (no renderer):
the named paw is 8 cm or more above the floor on the named side, the other three
are down, and the body stays upright at sizes 0.3, 0.65 and 1.
`test_model_reflex_designs_in_parallel_and_drops_unused_designs` still fails
some runs at its 350 ms wall-clock bound; it failed 2 of 8 runs both with and
without this change on the same machine.

Not validated: no live model was called, so every model behaviour above (reading
"the other way", setting `corrects`, stating `raised_paw`) is tested with
scripted answers only. Nothing was sent to hardware and nothing ran on Linux.

### What is still weak in the loop from voice to servo

1. **An acknowledgement is not a motion.** The spine reports `ok` when the
   firmware answers; no joint position comes back. A wrong channel map, an
   unpowered servo or a stalled one all look the same. Left and right here are
   the manifest's; the installed firmware and its channel map are unverified.
   Sending a pose that changes only R3 and watching which foot moves settles it.
2. **Stock turn direction is unconfirmed.** In MuJoCo (`sim.motions.play_native`)
   `turn_left` ends at yaw −103° (clockwise seen from above, towards the robot's
   right) and `turn_right` at +103°, against their names. The existing test
   only asserts a rotation of more than 45°. The designer's turning recipe was
   fitted in the same simulator, so a designed "turn left" and the stock
   `turn_left` may go opposite ways. If the robot turns as the simulator does,
   swap the two names in `TURNS`.
3. **Designed joint keys are not checked for balance.** Axes motions are
   projected into the standable space; joint keys are only clamped to soft
   limits. In simulation a front paw lifted without the diagonal brace tips the
   body over. The `raised_paw` check corrects the side, not the stability.
4. **Keys can ask for more speed than the servos have.** At the reference
   firmware's 300°/s a 180° move takes 0.6 s; a shorter key is cut short without
   notice. The installed firmware's rate is unverified.
5. **`corrects` is the reflex model's judgement.** A wrong `true` hides a good
   learned motion from reuse. The entry and the remark stay in `library.json`;
   removing its `rejected` key restores it.
6. **Startup after a power cut.** `memory.jsonl` and `config.json` are still
   written in place; a truncated last line or an empty file raises at start.
7. Axes motions still drop into the crouch and stand up again; only the prompt
   changed. One worker handles remarks in order, so a slow design delays the next.

### Deployment and physical right-paw confirmation

November 30: pushed `8778135` to `fix/sesame-few-shot` and the existing PR head,
`feedback/sesame-mind-design-20261128`; cherry-picked on the Pi as `1fbf719`.
The five targeted suites passed 100 tests on macOS. On the Pi, 93 passed;
six existing native-motion tests could not load unresolved Git LFS mesh
pointers, and the previously failing renderer-teardown test was deselected.
These are not a claim of complete Linux simulation validation.

A read-only check against the Pi's real library excluded only
`right_paw_high_five` (its actual raised paw is front-left). `moonwalk_glide`
remained reusable; the library bytes were unchanged. English and Japanese
left/right wave requests resolved to `wave` and `wave_right` respectively.
Restarted the mind service without flashing firmware; solo play stayed off.

After the subsequent Pi reboot, Grisha physically confirmed: “The demo robot
successfully waves with their right hand this time, so that works.” This is
physical acceptance of the right-paw wave, alongside the earlier confirmed
stock bow and moonwalk. Japanese speech recognition and physical left-paw
acceptance still require their own checks.

### Speech-script retry

The cloud wrapper now lives in `tools/sesame_stt.py`. English/Japanese cloud
transcripts retain the existing fast path. Letters outside those scripts
(including the observed Telugu and Arabic outputs) trigger the existing local
Whisper binary with the same original WAV, model, language and decoding flags.
This is an audio retry, not a guessed transliteration. The exhibition ear passes
`-l ja`; this can also recover Japanese renderings of English dance names.
The wrapper's provider/retry diagnostics now reach the ear journal.

Deepgram's primary documentation explicitly says language hints bias detection
but do not restrict it: https://developers.deepgram.com/docs/multilingual-code-switching

Validation: 36 local STT/ear/radio tests pass, including the observed scripts,
English/Japanese preservation and original-audio fallback. Retained clip
`20261130-095303.wav` produced `左足を動かしてください。` through both the live
cloud wrapper and the local Japanese model. The earlier failed Telugu clips
were no longer present in the rolling 30-clip buffer, so their exact audio was
not replayed. This does not resolve same-script mishearings such as pose/pause
or prove the fallback recovers every wrong-script request. No replay went to
the robot.
