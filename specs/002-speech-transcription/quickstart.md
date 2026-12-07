# Quickstart: Validate Transcription

Needs a Deepgram key; see [shared quickstart](../000-overview/quickstart.md).

| Check | Do | Expect |
|---|---|---|
| Live text | Speak | Interim then final text |
| Order | Speak five sentences | Five turns, correct order and UTC times |
| Pause | Pause about 2 s mid-sentence | One turn |
| Unclear | Make noise or mumble | Repeat request, at most 2 |
| Provider failure | Use an invalid key mid-test or the fake failure mode | Bounded retries, error shown, turns kept |
| Accuracy | Read `tests/audio/script.md` clear, paused, noisy | Word accuracy for listed technical terms recorded in `docs/m2-results.md`; clear at least 90% |
| Usage | Query provider usage | STT rows with audio seconds |
