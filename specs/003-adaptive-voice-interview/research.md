# Research: Adaptive Voice Interview

LiveKit points were checked against docs.livekit.io on 2026-12-04 (extracted text; no code was run). LLM choices are in [shared research](../000-overview/research.md) section 5.

## 1. Controlling the loop
- Decision: in `on_user_turn_completed`, run evaluator and rules, call `session.say(text)`, then raise `StopResponse`.
- Unconfirmed: this combination is not shown in the docs. Spike first.

## 2. Answer boundaries
- Decision: if speech resumes before evaluation returns, cancel it and join the text into one answer (`answer_turn_ids` holds several).
- Candidate cannot interrupt a question (`allow_interruptions=False`) to keep turns clean.

## 3. Text-to-speech
- Decision: Deepgram `aura-2-andromeda-en`.
- Failure: show the question as text and allow `retry_speech`; mark the error recoverable so the session does not close.

## 4. Timers
- Decision: one session timer from `started_at` for the duration limit; a 20 s silence timer after each question (repeat up to 2 times, then NOT_DEMONSTRATED).
- On expiry, an answer already captured is evaluated with at most one attempt, then the interview closes.

## 5. Latency
- Decision: measure end of candidate speech to first interviewer audio per turn. If p90 exceeds 5 s, compare lower effort and the cheaper model in 005.

## 6. Spike results (T003, 2026-12-07, stand-in STT and TTS)
- Verified: `session.say()` called from the application's own task plays audio and publishes the text on `lk.transcription`, with no LLM. `on_user_turn_completed` only hands the answer over and raises `StopResponse` (replaces section 1: nothing is spoken from inside the hook).
- TTS failure: `max_retry=2` gives 3 attempts, then an `error` event with `recoverable=False`; `say()` returns normally and the session stays open when `max_unrecoverable_errors` is high. No transcript is published for a failed line.
- Interruptions are disabled with `turn_handling={"interruption": {"enabled": False}}`.
- LLM: `beta.messages.parse` accepts structured output, effort and `fallbacks="default"` together (checked against a mock server, not the live API). Fallback is sent only for model families that offer it, so not for Haiku.
