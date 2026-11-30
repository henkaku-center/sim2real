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
