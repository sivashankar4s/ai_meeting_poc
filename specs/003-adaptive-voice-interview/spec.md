# Feature Specification: Adaptive voice interview

**Feature Branch**: `003-adaptive-voice-interview`

**Created**: 2026-12-04

**Status**: Draft

**Priority**: P3  
**Depends on**: 001, 002  
**Overview**: [POC overview](../000-overview/spec.md)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Adaptive voice interview (Priority: P3)

The AI interviewer greets the candidate, asks configured technical questions by voice and
on screen, evaluates each answer against expected concepts, asks at most one follow-up per
question, and ends the interview.

**Why this priority**: This is the core value being validated. It builds on stories 1 and 2.

**Independent Test**: Run the sample Senior Java Developer interview end to end. Evaluation can also be tested earlier using saved answer text.

**Acceptance Scenarios**:

1. **Given** the interviewer has joined, **When** the interview starts, **Then** it greets the candidate and asks the first question by voice and text.
2. **Given** a strong answer, **When** evaluated, **Then** the interviewer asks one deeper follow-up or moves to the next question.
3. **Given** a partially correct answer, **When** evaluated, **Then** the interviewer asks one clarification or practical follow-up.
4. **Given** an incorrect answer, **When** evaluated, **Then** at most one foundational follow-up is asked, and only if useful.
5. **Given** no answer after the configured attempts, **When** the limit is reached, **Then** the question is recorded as not demonstrated and the interview moves on.
6. **Given** a question that already had its follow-up, **When** the evaluation proposes another, **Then** the proposal is rejected and the next question is asked.
7. **Given** an interview in progress, **When** all questions finish, **Then** the session is COMPLETED.
8. **Given** an interview in progress, **When** the candidate ends it, **Then** existing turns are kept and the session is ENDED_BY_CANDIDATE.
9. **Given** an interview in progress, **When** the time limit is reached, **Then** available data is finalized, the session is COMPLETED with end reason "time expired", and a report is produced.

### Edge Cases

- LLM times out or returns output not matching the expected structure: retry once, then record the failure and continue without scoring the answer.
- Text-to-speech fails: show the question as text and allow a retry.
- Time limit is reached while the candidate is speaking: keep what was captured and end the session.

## Requirements *(mandatory)*

### Functional Requirements

IDs are unique across the whole POC.

- **FR-010**: System MUST deliver each question and follow-up by voice and show the same text on screen.
- **FR-011**: System MUST evaluate each answer by technical meaning, not keyword matching, against that question's expected concepts.
- **FR-012**: Each evaluation MUST record assessment, demonstrated concepts, missing concepts, rationale, confidence, proposed action and any follow-up question. Assessment values MUST distinguish strong, partially correct, incorrect and not demonstrated.
- **FR-013**: System MUST validate evaluation output before using it.
- **FR-014**: System MUST generate follow-ups relevant to the candidate's answer and enforce the configured maximum (default 1 per question).
- **FR-015**: The interview rules, not the AI model, MUST decide state changes. States are CREATED, JOINED, IN_PROGRESS, COMPLETED, ENDED_BY_CANDIDATE and FAILED.
- **FR-016**: System MUST end the interview when all questions are done, the candidate ends it, the time limit is reached or an unrecoverable failure occurs, and MUST record the end reason.
- **FR-017**: Candidates MUST be able to end the interview at any time.
- **FR-019**: System MUST bound retries for speech-to-text, LLM and text-to-speech failures as described in Edge Cases, and record each failure.
- **FR-029**: System MUST avoid unnecessary AI usage: evaluation receives only the current question, rubric and answer; output length is limited; fixed actions do not call the LLM; static questions and profiles are reused.

### Key Entities

- **Interview Session**: one interview; identifier, candidate/test identifier, role profile, state, end reason, room, start and end time, duration.
- **Role Profile**: role, experience level, topics, questions with expected concepts, interview limits.
- **Answer Evaluation**: session, question, answer turn, assessment, demonstrated concepts (evidence), missing concepts, rationale, confidence, proposed action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-002**: The sample interview (5 questions, 10 minutes) completes end to end in at least 9 of 10 test runs.
- **SC-005**: The next spoken response starts within 5 seconds of the candidate finishing, in at least 90% of turns.
- **SC-007**: No session ever exceeds the configured follow-up limit or question count.
- **SC-010**: Each failure scenario listed in Edge Cases produces its described behavior without losing already collected data.

## Assumptions

- The targets in SC-001, SC-002, SC-004, SC-005 and SC-006 are proposed defaults; the source document asks for measurement but sets no thresholds.
- Question text and expected concepts are prepared in advance for the sample profile; follow-ups are generated during the interview.
- Interviews are audio-based; candidate video is not required.
