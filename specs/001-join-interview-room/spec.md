# Feature Specification: Join a live interview room

**Feature Branch**: `001-join-interview-room`

**Created**: 2026-12-04

**Status**: Draft

**Priority**: P1  
**Depends on**: None  
**Overview**: [POC overview](../000-overview/spec.md)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Join a live interview room (Priority: P1)

A candidate opens the application in a browser, is told their voice is processed by AI
services, selects Join Interview, allows microphone access, and is connected to a room
where the AI interviewer is present and both can hear each other.

**Why this priority**: Nothing else works without two-way live audio.

**Independent Test**: Join a prepared session and confirm audio flows in both directions.

**Acceptance Scenarios**:

1. **Given** a created session, **When** the candidate selects Join and allows the microphone, **Then** the candidate enters the room and the AI interviewer joins it.
2. **Given** the join screen, **When** microphone permission is denied, **Then** an error is shown and the candidate can retry.
3. **Given** a connected candidate, **When** the connection drops, **Then** a reconnect status is shown and the interview resumes if the connection returns.
4. **Given** an invalid or already ended session, **When** the candidate tries to join, **Then** access to the room is refused with a clear message.

### Edge Cases

- Candidate does not reconnect, or a failure cannot be recovered: session becomes FAILED and collected data is kept.
- Candidate joins but the AI interviewer never arrives: show an error rather than waiting indefinitely.

## Requirements *(mandatory)*

### Functional Requirements

IDs are unique across the whole POC.

- **FR-001**: System MUST allow creating a test interview from a predefined profile: role, experience, topics, duration, question count, maximum follow-ups per question, and for each question its expected concepts.
- **FR-002**: System MUST tell candidates their voice is processed by AI services before they join.
- **FR-003**: System MUST validate the session before admitting a candidate, using short-lived room access credentials.
- **FR-004**: The AI interviewer MUST join the same room as the candidate and exchange live audio.
- **FR-005**: System MUST support one candidate and one AI interviewer per session, in English.
- **FR-018**: System MUST show reconnect status on connection loss and keep collected data.
- **FR-026**: Logs MUST identify session, turn and provider call.
- **FR-027**: Provider keys and media server secrets MUST never reach the candidate's browser.

### Key Entities

- **Interview Session**: one interview; identifier, candidate/test identifier, role profile, state, end reason, room, start and end time, duration.
- **Role Profile**: role, experience level, topics, questions with expected concepts, interview limits.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A candidate can go from opening the application to hearing the first question in under 1 minute.
- **SC-010**: Each failure scenario listed in Edge Cases produces its described behavior without losing already collected data.

## Assumptions

- Candidates use a modern desktop browser with a working microphone and stable internet.
- One interview at a time is enough; scaling is out of scope.
