# Tasks: Video Interview with an Animated Interviewer

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/ui.md](contracts/ui.md), [quickstart.md](quickstart.md)

**Requires**: features 001 and 003 (built).

**Tests**: Included, as the constitution requires. They use a stand-in audio level and camera and need no hardware or key.

**Backend**: no change. `backend/tests/unit/test_tokens.py` already checks that the candidate may publish the microphone only (SC-015).

**Needs from people**: a camera and microphone (T017, T018), five test candidates (T020).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

No setup: no new library, project or configuration.

## Phase 2: Foundational

No shared prerequisite: the two stories can be built and tested separately.

## Phase 3: User Story 1 - Interviewer that can be seen speaking (Priority: P1, MVP)

**Goal**: an animated interviewer whose mouth moves in time with its voice.

**Independent Test**: run a voice interview and watch the character through every spoken line; no camera needed.

### Tests (write first and see them fail)

- [X] T001 [P] [US1] Tests in `frontend/tests/avatar.test.tsx`: mouth opening stays within 0..1, is 0 with no voice or silence, opens on speech and closes within 0.2 s of silence (data-model.md `Mouth opening`); the character is labelled "AI interviewer"; the unavailable message from [contracts/ui.md](contracts/ui.md); the join flow stores and clears the voice and reports unavailability without changing screen

### Implementation

- [X] T002 [P] [US1] Implement the level-to-opening function with fast opening and release in `frontend/src/components/Avatar/mouth.ts` (data-model.md `Mouth opening`, `VoiceLevel.level`)
- [X] T003 [US1] Implement the inline SVG character in `frontend/src/components/Avatar/Avatar.tsx`: one `requestAnimationFrame` loop that sets the mouth directly on the element (no React state per frame), neutral idle face, no reaction to answers (FR-034), loop stopped on unmount; styles in `frontend/src/styles.css`
- [X] T004 [US1] In `frontend/src/services/room.ts`, create an analyser for the interviewer's audio track with `createAudioAnalyser` and the options in [research.md](research.md) section 1; add `onVoice` and `onVoiceUnavailable` to `RoomHandlers`; close the analyser when the track goes or the room disconnects; resume analysis in `startAudio` (data-model.md `VoiceLevel.level`)
- [X] T005 [US1] Add data-model.md `JoinState.voice` and `JoinState.avatarUnavailable` to `frontend/src/pages/joinMachine.ts`, fed by the new handlers
- [X] T006 [US1] Show the character, or the unavailable message, in `frontend/src/components/InterviewRoom/InterviewRoom.tsx`, keeping the question and transcript as they are (FR-036)

**Checkpoint**: T001 and earlier frontend tests pass; a stand-in interview shows the character moving with the tone.

## Phase 4: User Story 2 - Candidate takes part on camera (Priority: P2)

**Goal**: the camera is required to join, the candidate sees themselves, and video goes nowhere.

**Independent Test**: join with a working, blocked and missing camera, then stop the camera mid-interview.

### Tests (write first and see them fail)

- [ ] T007 [P] [US2] Tests in `frontend/tests/camera.test.tsx`: no server call when the camera fails; the message for each error name in [contracts/ui.md](contracts/ui.md); retry succeeds; camera loss sets and clears the warning without leaving the screen; restore asks for the camera again; every track is stopped on ended, refused, interviewer unavailable and leave; the join screen states the camera notice
- [ ] T008 [US2] Add a stand-in `requestCamera` to the join flow setup in `frontend/tests/joinFlow.test.tsx` and `frontend/tests/question.test.tsx`

### Implementation

- [ ] T009 [P] [US2] Implement `requestCamera` in `frontend/src/services/camera.ts` returning data-model.md `CameraHandle.stream`, `CameraHandle.onChange` and `CameraHandle.stop`, watching `ended`, `mute` and `unmute` ([research.md](research.md) section 4); the video is never published or recorded
- [ ] T010 [US2] In `frontend/src/pages/joinMachine.ts`: require the camera after the microphone and before any server call; add data-model.md `JoinState.screen` value `camera_unavailable`, `JoinState.camera` and `JoinState.cameraLost`; add a restore action; release the camera in one place whenever a finished screen is entered
- [ ] T011 [P] [US2] Implement `frontend/src/components/SelfView/SelfView.tsx`: muted local video labelled "You", with the lost-camera alert and restore button; styles in `frontend/src/styles.css`
- [ ] T012 [US2] In `frontend/src/pages/JoinPage.tsx`, pass `requestCamera` to the flow, state the camera notice before joining, and show the camera error with Retry
- [ ] T013 [US2] Show the self-view beside the character in `frontend/src/components/InterviewRoom/InterviewRoom.tsx`

**Checkpoint**: T007 and all earlier tests pass.

## Phase 5: Polish

- [ ] T014 [P] Add an opt-in console log (a `localStorage` flag) of voice-threshold and mouth open/close times in `frontend/src/components/Avatar/Avatar.tsx`, for SC-012
- [ ] T015 [P] Update `README.md`: a camera is required, how video is handled, the character
- [ ] T016 Run `npm test` and `npm run build` in `frontend/` and `uv run pytest` in `backend/`; fix failures
- [ ] T017 Run the [quickstart.md](quickstart.md) checks in a browser, using a fake camera where possible, and record them, including what was not run, in `docs/m6-results.md`
- [ ] T018 With the real voice, measure mouth timing per spoken line (SC-012), tune the analyser options if needed, and record in `docs/m6-results.md`
- [ ] T019 Compare response delay with and without the feature using `app.evaluation.run_check` (SC-014) and record in `docs/m6-results.md`
- [ ] T020 Ask five test candidates whether the mouth matched the speech (SC-013) and record the answers in `docs/m6-results.md`
- [ ] T021 [P] Record the scope change in the feature table of `specs/000-overview/spec.md` and add video and the animated interviewer to the limitations or findings in `docs/feasibility.md`

## Dependencies & Execution Order

- US1 and US2 are independent in behaviour, but both edit `joinMachine.ts`, `InterviewRoom.tsx` and `styles.css`: do US1 first.
- T001 → T002 → T003. T004 → T005 → T006.
- T007, T008 → T010. T009 → T010 → T012. T011 → T013.
- T014 → T018. T016 → T017 → T018, T019, T020.

## Parallel Opportunities

- US1: T001 and T002; T004 alongside T002-T003.
- US2: T007, T009 and T011.
- Polish: T015 and T021.

## Implementation Strategy

**MVP**: User Story 1 (T001-T006). It gives the visible lip-synced interviewer, needs no camera
and can be shown with stand-in providers. User Story 2 then adds the camera, followed by the
browser checks and measurements. The constitution still needs updating for the scope change
(`/speckit-constitution`).
