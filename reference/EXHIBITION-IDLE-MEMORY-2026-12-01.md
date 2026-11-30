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

Deployment was attempted but SSH became unreachable during transfer; file state
on the Pi is unconfirmed. Verify hashes before completing the transfer. Do not
claim the running process has adopted it: restarting the mind invokes its startup
robot wake/stand path, so this unattended pass does not restart it. The current
process was active at the last successful check; staged files will load after
the planned charger reboot once deployment is verified.
Private notes, all 95 learned library entries and settings are preserved.
