# Exhibition few-shot update — November 30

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
