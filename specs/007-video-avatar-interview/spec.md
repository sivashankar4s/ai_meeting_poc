# Feature Specification: Video interview with an animated interviewer

**Feature Branch**: `007-video-avatar-interview`

**Created**: 2026-12-08

**Status**: Draft

**Priority**: P7  
**Depends on**: 001, 003  
**Overview**: [POC overview](../000-overview/spec.md)

**Input**: User description: "Video-enabled interview meeting with an animated interviewer avatar. The candidate's camera is shown live in the meeting; it is required to take the interview; video is never stored or analysed. The AI interviewer appears as an animated character (not a photorealistic human) drawn in the candidate's browser, which speaks the interview questions with lip sync to the interviewer's voice. No new hosted avatar vendor. This extends the approved POC scope (user decision 2026-12-08)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Interviewer that can be seen speaking (Priority: P1)

During the interview the candidate sees an animated interviewer character whose mouth moves in time
with the interviewer's voice, so the session feels like talking to someone rather than to a page.

**Why this priority**: It is the main change the candidate experiences, and it is useful with or
without the camera.

**Independent Test**: Run a voice interview and watch the character while each line is spoken.

**Acceptance Scenarios**:

1. **Given** a candidate in the interview, **When** the interviewer speaks any line (greeting, question, follow-up, repeat request or closing), **Then** the character's mouth moves in time with the voice and stops when the voice stops.
2. **Given** the interviewer is silent, **When** the candidate is answering or the system is assessing, **Then** the character shows a neutral idle state with a closed mouth.
3. **Given** the character cannot be shown on the candidate's device, **When** the interview runs, **Then** it continues with voice and on-screen text and the candidate is told the character is unavailable.
4. **Given** the interviewer's voice fails, **When** a question is shown as text instead, **Then** the character stays idle and does not appear to speak.

---

### User Story 2 - Candidate takes part on camera (Priority: P2)

The candidate turns on their camera to join, and sees themselves in the meeting next to the
interviewer for as long as the interview runs.

**Why this priority**: It completes the meeting experience. The interview itself does not use the
video.

**Independent Test**: Join with a working camera, with permission denied and with no camera, then
turn the camera off during an interview.

**Acceptance Scenarios**:

1. **Given** the join screen, **When** the candidate reads it, **Then** they are told a camera is required and that video is shown live only, not stored or analysed.
2. **Given** a working camera and microphone, **When** the candidate allows both and joins, **Then** their own video is shown in the meeting.
3. **Given** camera permission is denied or no camera is found, **When** the candidate tries to join, **Then** they cannot enter, the reason is shown and they can retry.
4. **Given** a running interview, **When** the camera stops or is turned off, **Then** a warning asks the candidate to restore it, and the interview continues without losing data.
5. **Given** the interview has ended, **When** the end screen is shown, **Then** the camera is released and its in-use indicator goes off.

### Edge Cases

- The camera is already in use by another application: treated as unavailable at join, with a message that says so.
- The connection drops and returns: the candidate's video and the character resume with the interview.
- The browser tab is hidden while the interviewer speaks: audio continues, and the character matches the voice again when the tab is visible.
- The candidate's device is too slow to animate smoothly: the interview's audio and timing are unaffected.

## Requirements *(mandatory)*

### Functional Requirements

IDs are unique across the whole POC.

- **FR-032**: The meeting MUST show an animated, clearly non-photorealistic interviewer character, labelled as an AI interviewer.
- **FR-033**: The character's mouth MUST move in time with all interviewer speech and be at rest when there is none.
- **FR-034**: The character MUST NOT show reactions that signal how an answer is being assessed.
- **FR-035**: The character MUST work without any additional third-party avatar service or per-minute avatar fee.
- **FR-036**: Questions MUST remain available as on-screen text, and a failure of the character MUST NOT stop or delay the interview.
- **FR-037**: A working camera MUST be required to join. Before joining, candidates MUST be told this and how their video is handled.
- **FR-038**: The candidate's video MUST be shown live to the candidate during the interview, and MUST NOT be stored, analysed or sent to any AI service.
- **FR-039**: If the camera stops during an interview, the system MUST warn the candidate and continue the interview.
- **FR-040**: The camera MUST be released when the interview ends or the candidate leaves.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-012**: In at least 95% of spoken lines, the character's mouth starts and stops moving within 0.2 seconds of the voice.
- **SC-013**: At least 4 of 5 test candidates say the mouth appears to match the speech.
- **SC-014**: With camera and character on, the next spoken response still starts within 5 seconds in at least 90% of turns, and no more than 0.2 seconds slower than without them.
- **SC-015**: In 100% of test runs, no candidate video is found in stored data or in anything sent to AI services.
- **SC-016**: Each camera scenario in User Story 2 behaves as described in 100% of test runs.

## Assumptions

- **Scope change**: video and an avatar were not in the approved POC scope. They are added by the user's decision of 2026-12-08.
- The candidate and the AI interviewer are still the only participants, so nobody else needs to watch the candidate's video. Keeping it on the candidate's device meets this feature.
- A camera turned off mid-interview leads to a warning, not a pause or an end, so that a hardware fault does not cost the candidate the interview.
- The camera requirement excludes candidates without a camera. This is accepted for the POC and should be revisited, with accessibility, before real use.
- One fixed character is enough; choosing or customising it is out of scope.
- Eye contact, gestures and facial expressions beyond a neutral idle state are out of scope.
- Face, attention or integrity monitoring remains out of scope.
- Recording stays audio only and is covered by feature 006.
- Candidates use a modern desktop browser.
