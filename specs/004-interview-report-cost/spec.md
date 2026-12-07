# Feature Specification: Interview report with usage and cost

**Feature Branch**: `004-interview-report-cost`

**Created**: 2026-12-04

**Status**: Draft

**Priority**: P4  
**Depends on**: 001, 002, 003  
**Overview**: [POC overview](../000-overview/spec.md)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Interview report with usage and cost (Priority: P4)

After the interview, a reviewer retrieves a report of what was asked and answered, how each
answer was assessed, and what the session cost.

**Why this priority**: Needed to judge assessment quality and cost, but requires a completed interview.

**Independent Test**: Generate a report from a stored session and check it against the session's turns and provider calls.

**Acceptance Scenarios**:

1. **Given** an ended session, **When** the report is requested, **Then** it contains every item listed in FR-022.
2. **Given** a session that ended early or failed, **When** the report is requested, **Then** it shows the available data, the final state and which questions were not asked.
3. **Given** a report, **When** the reviewer reads the cost section, **Then** speech-to-text, LLM and text-to-speech costs are shown separately with a total.

### Edge Cases

- Session ended early or failed: the report shows available data, final state and questions not asked.
- A provider price is not configured: cost is shown as unknown, never as zero.

## Requirements *(mandatory)*

### Functional Requirements

IDs are unique across the whole POC.

- **FR-020**: System MUST persist sessions, role profiles, turns, evaluations and provider usage.
- **FR-021**: Transcript content MUST be kept separate from evaluation results, with each evaluation linked to its question and answer.
- **FR-022**: System MUST produce a report with: session ID, candidate/test identifier, role and experience, questions asked, candidate responses, full transcript, evaluations, demonstrated and missing concepts, follow-ups, session duration, final state and end reason, and provider usage with estimated cost.
- **FR-023**: Session status and report MUST be retrievable by session ID. No access check is applied, so the POC MUST run only in a local or otherwise non-public environment with synthetic or approved test data.
- **FR-024**: System MUST capture for each session: speech-to-text audio duration, text-to-speech duration or character count, LLM input and output tokens, LLM call count, and latency for each of the three AI capabilities.
- **FR-025**: System MUST estimate cost per capability and per session from documented, configurable provider prices.

### Key Entities

- **Answer Evaluation**: session, question, answer turn, assessment, demonstrated concepts (evidence), missing concepts, rationale, confidence, proposed action.
- **Provider Usage**: session and turn, provider, model, capability, tokens, audio duration or characters, latency, estimated cost, outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-008**: Every completed session has a retrievable report with every AI provider call recorded, usage the provider did not report flagged as unknown rather than omitted, and a cost estimate split by capability.

## Assumptions

- Source requirement "restrict transcript and report access" is met only by keeping the environment non-public (see Clarifications). This must be revisited before any real candidate data or shared deployment.
