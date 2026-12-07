# Feature Specification: Speech becomes a stored transcript

**Feature Branch**: `002-speech-transcription`

**Created**: 2026-12-04

**Status**: Draft

**Priority**: P2  
**Depends on**: 001  
**Overview**: [POC overview](../000-overview/spec.md)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Speech becomes a stored transcript (Priority: P2)

The candidate speaks and sees the words appear in a transcript that is saved in order.

**Why this priority**: Transcription quality is a main feasibility risk and evaluation depends on it.

**Independent Test**: Speak scripted technical sentences and compare the stored transcript with the script.

**Acceptance Scenarios**:

1. **Given** a connected candidate, **When** they speak, **Then** the transcript is shown on screen, with interim text where the speech service supports it.
2. **Given** the candidate stops speaking, **When** the end of the turn is detected, **Then** the final text is stored with speaker, sequence number and timestamps.
3. **Given** an empty or unclear transcript, **When** it is received, **Then** the interviewer asks the candidate to repeat and no assessment is recorded against them.

### Edge Cases

- Candidate pauses mid-answer: a short pause must not end the turn prematurely.
- Background noise produces text when nobody spoke: treat as unclear and ask to repeat.
- Speech-to-text provider fails: retry a limited number of times, then record the failure.
- Candidate keeps giving unclear audio: stop asking to repeat after the configured attempts and move on without penalty.

## Requirements *(mandatory)*

### Functional Requirements

IDs are unique across the whole POC.

- **FR-006**: System MUST detect when the candidate starts and finishes speaking.
- **FR-007**: System MUST convert candidate speech into text, including technical terminology, and display the transcript, with interim text where supported.
- **FR-008**: System MUST store every candidate and interviewer turn in order with speaker, text and UTC timestamps.
- **FR-009**: System MUST ask the candidate to repeat when a transcript is empty, incomplete or unclear, up to a configured number of attempts, without penalizing them.

### Key Entities

- **Conversation Turn**: session, sequence number, speaker, text, timestamps.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-003**: 100% of spoken turns in a completed session appear in the stored transcript in the correct order.
- **SC-004**: Technical-term transcription accuracy is measured for clear, paused and noisy speech; target at least 90% for clear speech.
- **SC-010**: Each failure scenario listed in Edge Cases produces its described behavior without losing already collected data.

## Assumptions

- The targets in SC-001, SC-002, SC-004, SC-005 and SC-006 are proposed defaults; the source document asks for measurement but sets no thresholds.
- The unclear-answer and silence retry limit defaults to 2 attempts and is configurable.
- Speech-to-text, LLM and text-to-speech vendors will be chosen during planning.
