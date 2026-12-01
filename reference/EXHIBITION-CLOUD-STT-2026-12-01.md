# Exhibition speech: cloud-only, December 1

Grisha explicitly rejected local Whisper and requested bilingual English/Japanese
Deepgram as the primary recognizer. `tools/sesame_stt.py` now has no local-exec
path, including missing configuration, malformed arguments, network failure,
unexpected script and the obsolete `SESAME_STT=whisper` flag. Failure returns
exit 1 and no transcript. Existing callers log the failure and send no command.

Installed at `/usr/local/bin/sesame-stt` on the Pi. The legacy `whisper-cli`
symlink still points to this cloud adapter for caller compatibility; it does not
run Whisper. Old model/binary files were not erased, but no adapter fallback can
invoke them. No mind or microphone service restart was necessary: each clip
launches the adapter anew. No robot movement was sent during verification.

Tests: 18 passed locally and 18 passed on Pi, including failure paths proving
that local exec is never called. Actual missing-file invocation returned 1 with
an explicit cloud-only message. Mind, projector and hero services remained active.

The actual deployed Cloud Run source archive was inspected. Its speech provider
is Deepgram through the Kotoleaf gateway, not an OpenAI transcriber. Kotoleaf's
local canonical query builder selects nova-3, language=multi and en/ja hints.
The Pi's `-l ja` legacy argument does not alter that gateway selection; don't
confuse that fact with proof the gateway lacked language hints.

**Recognition quality remains unresolved.** One bounded, transcription-only
cloud retest of the saved Japanese right-hand request still returned the same
English gibberish in 1.21 seconds. It was not submitted to `/say` or motion APIs.
Removing local fallback is verified; improved Japanese recognition is not.
Do not label bilingual model configuration alone as an accent-robust result.
