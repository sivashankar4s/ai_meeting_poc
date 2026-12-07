# Room Contract (agent and browser)

- Audio: candidate publishes one microphone track; agent publishes one audio track.
- Transcript: LiveKit transcription streams, interim and final, for both speakers.
- Data topic `interview.events` (agent to browser, JSON `{type, ...}`):
  `state {status, end_reason?}`, `question {question_id, text, is_followup, index, total}`,
  `repeat_request {text}`, `tts_failed {text}`, `error {code, message}`.
- `state` is sent for JOINED, IN_PROGRESS and the final states set by the agent.
- Spoken interviewer lines reach the transcript through `lk.transcription`; the browser adds a line itself only after `tts_failed`.
- `repeat_request` carries the full spoken line and is informational.
- Browser to agent: RPC `retry_speech` (replay last question). Ending uses the HTTP `end` endpoint, which closes the room.
