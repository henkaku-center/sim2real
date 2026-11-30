# Exhibition idle memory — December 1, 2026

At the 01:00 JST review, the deployed mind's default 300-second idle loop was
found to re-summarize the same last 50 events repeatedly. The privately cleaned
notes had already been rewritten at 15:56 UTC on November 30. The two specific
old wave/silence phrases checked had not returned, but unchanged-history
re-summarization incurs unnecessary model requests and can reinforce guesses.

The worker now attempts one idle reflection per incoming batch, including one
initial attempt after startup. New input enables a subsequent reflection. The
explicit admin rumination endpoint remains available. Failure is not retried
every idle period without new input; manual reflection or new input can retry.

The summarizer prompt now retains personality and expressive preferences while
dropping unsupported anatomy, timing, language and physical-success claims.
It explicitly treats old notes as fallible and subordinate to current requests,
anatomy and settings. No dispatch, motion spec, firmware or library is changed.

Validation: 67 focused mind tests passed locally, including a deterministic
queue regression showing repeated idle timeouts cause no repeat reflection and
new input re-enables it. No external model calls or physical motion tests.

## 03:00 JST deployment verification

SSH recovered. The source transfer had completed at 16:06 UTC: its SHA-256
matched the tested local source, while the test and handoff had not transferred.
Those missing files were copied, with no service restart by this owner.

The mind's observed process start is 16:47:23 UTC, after the source replacement;
notes were last rewritten at 16:52:29 UTC and remained unchanged at this check.
This is consistent with the new one-shot idle behavior. The intervening start
was not initiated by this owner; its cause was not established. Do not infer
that the original charger has been restored. All five exhibition services are
active and the learned library still has 95 entries.

Pi verification: the full focused file printed 67 passes but then exited 139
after a simulated-robot renderer thread failed without an OpenGL display.
This is NOT a clean suite pass. The isolated new idle-reflection regression then
passed cleanly (1 passed, 66 deselected, exit 0), without renderer/model calls.
The local 67-test pass above is separate. Do not repeat headless renderer tests
on the Pi merely to recheck this text/queue change.

No physical motion test, deliberate mind restart, cloud model call or private
settings/library write was performed during this pass.
