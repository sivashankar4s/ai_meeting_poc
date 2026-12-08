# Research: Video Interview with an Animated Interviewer

## 1. What drives the lip sync
- Decision: measure the loudness of the interviewer's audio track in the browser, once per animation frame, and map it to how far the mouth is open.
- Rationale: it follows the audio actually being received, so it stays in step by construction; it covers every spoken line, including the greeting clip; it works with any voice provider and needs no backend change.
- `livekit-client` 2.26.2 provides `createAudioAnalyser(track, options)` (read in the installed package). Its defaults (decibel range -100 to -80, smoothing 0.8) would hold the mouth open and lag, so pass about `fftSize: 512`, `smoothingTimeConstant: 0.3`, `minDecibels: -90`, `maxDecibels: -10`. Checked 2026-12-08 in headless Chrome with the greeting clip over a WebRTC loopback: speech reads about 0.12 to 0.22 and silence 0, so the mouth is closed at 0.08 and fully open at 0.22; it started within 20 ms of the received audio and stopped 30 to 70 ms after it. The real interviewer voice is not yet checked.
- Alternatives: mouth-shape timings from the voice provider (ties the character to a provider that offers them; not checked for Deepgram); an in-browser viseme model (better shapes, a new dependency and model file; fallback if SC-013 fails); a hosted avatar service (rejected by the user).

## 2. How the character is drawn
- Decision: an inline SVG face in a React component; only the mouth's shape changes, set directly on the element each frame, not through React state.
- Rationale: no assets, licences or libraries; cheap enough for slow devices.
- Alternatives: a 3D model (new libraries and a model to license); pre-drawn images per mouth position (assets to produce).

## 3. Where the camera video goes
- Decision: `getUserMedia({video: true})`, shown in a muted local `<video>`. It is not published to the room.
- Rationale: nobody else is in the meeting. The join token already allows the candidate to publish the microphone only (`backend/app/sessions/livekit.py`), so the server enforces FR-038 even if the page had a fault.
- Alternative: publish to the room; needed only if a reviewer watches live, and would require widening the token.

## 4. Detecting a lost camera
- Decision: watch the video track's `ended` (unplugged, permission withdrawn), `mute` and `unmute` (operating system or driver paused it) events. Offer "Turn camera back on", which asks for the camera again.
- Join errors by name: `NotAllowedError` (blocked), `NotFoundError` (no camera), `NotReadableError` (in use by another application), anything else (unavailable).
- Not covered: a physical shutter, which still delivers frames.

## 5. Measuring sync (SC-012)
- Decision: in a browser run, log when the level crosses the speaking threshold and when the mouth opens and closes, and compare per spoken line. Confirm by eye on a screen recording of a few lines, because this log cannot see the delay between the audio track and the loudspeaker.
