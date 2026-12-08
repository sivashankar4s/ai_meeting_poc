# Implementation Plan: Video Interview with an Animated Interviewer

**Branch**: `007-video-avatar-interview` | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

## Summary

A frontend-only change. An inline SVG interviewer character opens its mouth according to the
loudness of the interviewer's audio track as it plays in the browser. The candidate's camera is
read with the browser's media API and shown as a self-view; it is never published to the room.
No backend, database or provider change, and no new library.

**Requires first**: 001 and 003 (built).

## Technical Context

**Language/Version**: TypeScript 5.x, React 19, on Node 22
**Primary Dependencies**: `livekit-client` 2.26 (its `createAudioAnalyser` helper); no new libraries
**Storage**: none; nothing about video or the character is stored
**Testing**: Vitest with a stand-in audio level and camera; [quickstart.md](quickstart.md) in a browser; existing token test in pytest
**Target Platform**: desktop browser; local Windows machine
**Project Type**: web application plus agent worker (only the web application changes)
**Performance Goals**: mouth within 0.2 s of the voice (SC-012); no added response delay (SC-014)
**Constraints**: localhost only; candidate video stays on the candidate's device
**Scale/Scope**: one candidate, one character

## Constitution Check

| Principle | This feature | Pre | Post |
|---|---|---|---|
| I Deterministic control | Presentation only; no interview decisions | n/a | n/a |
| II Swappable providers | Lip sync reads the audio, so any voice provider works | Pass | Pass |
| III Measure everything | No new provider calls | Pass | Pass |
| IV Fair assessment | Character shows no reaction to answers; video not analysed | Pass | Pass |
| V Privacy and secrets | Camera use disclosed before joining; video never leaves the browser; recording unchanged | Pass | Pass |
| VI Layer by layer, keep it small | Character and camera each testable alone. **Adds scope outside the approved POC** | Justified | Justified |

## Project Structure

Documents in this folder: `research.md`, `data-model.md`, `contracts/`, `quickstart.md`.

```text
frontend/src/
├── components/Avatar/Avatar.tsx          # new: the character
├── components/Avatar/mouth.ts            # new: loudness to mouth opening
├── components/SelfView/SelfView.tsx      # new: camera self-view and warning
├── services/camera.ts                    # new: open, watch and release the camera
├── services/room.ts                      # expose the interviewer's audio level
├── pages/joinMachine.ts                  # camera required, lost and released
├── pages/JoinPage.tsx                    # camera notice and errors
├── components/InterviewRoom/InterviewRoom.tsx
└── styles.css
frontend/tests/                           # avatar.test.tsx, camera.test.tsx
```

**Structure Decision**: extends the [shared structure](../000-overview/plan.md).

## Order of work

1. Mouth mapping and character, fed by a stand-in level.
2. Interviewer audio level from the room.
3. Camera: required at join, self-view, loss warning, release.
4. Browser checks and timing measurement.

## Risks

- Loudness gives mouth opening only, not mouth shapes. SC-013 (4 of 5 people) may fail; the next
  step would then be an in-browser viseme model.
- Browsers can keep audio analysis suspended until a user action; the character must then be
  reported unavailable or resume with "Enable sound", never block the interview.
- A closed camera shutter gives black frames that are not detected, since video is not inspected.
- The camera requirement is enforced by the page only. The server never receives video, so it
  cannot check it.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Principle VI: video and avatar are outside the approved scope | Requested by the user on 2026-12-08 | Leaving them out does not meet the request. The overview feature list and constitution should record the scope change |
