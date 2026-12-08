# M6 Results: Video Interview with an Animated Interviewer (2026-12-08)

Partial record: automated tests and headless Chrome only. **No live interview, real camera or real
interviewer voice has been used with this feature.**

## Checks run

| Check | Result | How |
|---|---|---|
| Frontend tests and build | Pass: 47 tests | Stand-in voice level and camera |
| Candidate token allows the microphone only | Pass | Backend token test |
| Mouth timing | Starts within 20 ms of the audio, stops 30 to 70 ms after it (target 200 ms) | Greeting recording over a WebRTC loopback in the browser, 3 stretches of speech |
| Camera notice on the join screen | Pass | Fake camera |
| Self-view and character in the room | Pass | Fake camera, real local media server, no interviewer |
| Candidate sends audio only | Pass: server listed the microphone track only | Same run |
| Camera lost, then restored | Pass | Loss simulated in the page |
| Camera released at the end | Pass: all tracks ended | Interviewer never arrived |

The page's API calls were answered by the test, so no session was stored and no provider was called.

## Not run
- Lip sync inside a live interview and with the real voice (SC-012 per spoken line).
- Whether people think the mouth matches the speech (SC-013).
- Response delay with and without the feature (SC-014).
- A real camera: unplugged, withdrawn, or in use by another application.
- A real permission block in the browser (unit tests only).
- Camera release when an interview completes or the candidate leaves (unit tests only).
- Hidden tab, reconnection, and voice failure with the character on screen.
