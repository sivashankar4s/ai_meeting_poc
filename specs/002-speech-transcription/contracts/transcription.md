# Contract: Transcription

- STT adapter per [providers](../../000-overview/contracts/providers.md): `STT_PROVIDER=deepgram|fake`.
- Browser: `lk.transcription` stream as in research.md 3.
- Event `repeat_request {text}` on `interview.events`.
- POST `/sessions/{id}/turns` per [API](../../000-overview/contracts/api.md), for tests; the agent writes through the same service.
- Failure: if STT reports an unrecoverable error, retry at most 2 times, then show `error {code:"stt_failed"}`, record the usage row with outcome ERROR and keep stored turns.
