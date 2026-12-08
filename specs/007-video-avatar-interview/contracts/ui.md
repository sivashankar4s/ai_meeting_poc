# Contract: Interview Page

No HTTP or room-event change. The candidate's token still allows publishing the microphone only.

## Join flow dependencies

- `requestCamera(): Promise<CameraHandle>`, called after the microphone check and before any server call. Rejects with the browser's error name.
- `RoomHandlers.onVoice(voice: VoiceLevel | null)`: the interviewer's audio became available or went away.
- `RoomHandlers.onVoiceUnavailable()`: the audio plays but cannot be analysed.

Types are in [data-model.md](../data-model.md).

## What the candidate sees

| Situation | Shown |
|---|---|
| Join screen | "A camera is required. Your video is shown only to you. It is not stored, analysed or sent anywhere." |
| Camera blocked | "Camera access was blocked. Allow it in your browser's site settings, then retry." |
| No camera | "No camera was found. Connect one, then retry." |
| Camera busy | "Your camera is being used by another application. Close it, then retry." |
| Other camera error | "Your camera could not be started. Check it, then retry." |
| In the interview | The character labelled "AI interviewer", and the self-view labelled "You" |
| Camera lost | Alert "Your camera stopped. Turn it back on to continue on video." with a "Turn camera back on" button; the interview carries on |
| Character unavailable | "The animated interviewer is not available. The interview continues with voice and text." |

Questions and the transcript are shown as now. The character has no state that depends on an
answer's assessment.
