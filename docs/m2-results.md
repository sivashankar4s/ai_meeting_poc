# M2 Results: Speech Becomes a Stored Transcript (2026-12-04)

**Real speech-to-text has not been run: no Deepgram key was configured.** Everything below used the
stand-in provider, so it shows the pipeline works, not that transcription is accurate.

| Check | Result |
|---|---|
| Interim then final text in the browser | Pass (stand-in, headless Chrome) |
| Turns stored in order with confidence and timestamps | Pass |
| Usage rows linked to turns with delay (about 0.43-0.48 s, stand-in) | Pass |
| Repeat request, at most 2 | Unit tests only |
| Provider failure: bounded retries, message, ERROR usage row | Pass |
| Key absent from API responses and built frontend | Checked with no real key; repeat once one is set |
| Technical-term accuracy (target 90%) | **Not run** |
| 2 s pause stays one turn | **Not run** |
| Noisy audio | **Not run** |

## Observations
- A phrase still being spoken when the candidate leaves shows as interim text and is not stored.
- Endpointing (0.8 s to 3.0 s) and the 0.5 confidence threshold are untuned.
