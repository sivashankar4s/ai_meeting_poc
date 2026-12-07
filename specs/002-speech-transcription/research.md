# Research: Speech Transcription

LiveKit points were checked against docs.livekit.io on 2026-12-04 (extracted text; no code was run). See also [shared research](../000-overview/research.md).

## 1. Pipeline
- Decision: `AgentSession` with Silero VAD and the LiveKit turn detector; stop automatic replies by raising `StopResponse` in `on_user_turn_completed`.
- Unconfirmed: that `llm=None` is supported. Spike first.
- Alternative: consume the STT stream directly; more code for turn handling.

## 2. Transcription model
- Decision: Deepgram `nova-3`, English, with `keyterm` terms loaded per role profile.
- Alternative: Deepgram Flux (built-in end-of-turn); compare in feature 005.
- Endpointing delays: start from defaults and tune against paused speech; key names to confirm in the API reference.

## 3. Display
- Decision: browser handles the `lk.transcription` text stream, replacing interim text by `lk.segment_id` when `lk.transcription_final` is true.

## 4. Unclear detection
- Decision: empty text, or confidence below threshold if the SDK exposes one.
- The docs checked show no confidence on transcript events. If none is available, rely on empty text here and on the evaluator's UNCLEAR result in feature 003.

## 5. Repeat request before text-to-speech
- Decision: show the request as text in this feature; feature 003 speaks it.

## 6. Usage
- Decision: subscribe to the STT plugin's `metrics_collected` for `audio_duration`; take end-of-turn delay from message metrics.
- Streaming reports request duration as 0, so STT latency is measured as transcription delay.

## 7. Spike results (T005, 2026-12-04, livekit-agents 1.9.1, stand-in STT)
- Verified: `AgentSession` runs with no LLM; `StopResponse` in `on_user_turn_completed` prevents a reply; interim and final text arrive on `lk.transcription` sharing a segment id.
- **Supersedes section 4**: confidence is available as `ChatMessage.transcript_confidence`. `user_transcription_timeout` covers speech that produced no text.
- Turn detection: `inference.TurnDetector(version="v1-mini")` runs locally. Without the version, dev mode would call LiveKit Cloud. The `turn_detector` plugin is deprecated and not used.
- Endpointing: min 0.8 s, max 3.0 s (to be tuned with real speech).
- `close_on_disconnect=False` is required so reconnection keeps working.
- T006 (Deepgram, 2 s pause) has not been run: no key yet.
