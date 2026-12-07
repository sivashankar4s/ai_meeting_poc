# Feature Specification: Optional recording with consent

**Feature Branch**: `006-consent-recording`

**Created**: 2026-12-04

**Status**: Draft

**Priority**: P6  
**Depends on**: 001  
**Overview**: [POC overview](../000-overview/spec.md)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Optional recording with consent (Priority: P6)

When recording is enabled, the candidate is asked for consent and audio is recorded only if
they agree.

**Why this priority**: Optional; the POC succeeds without it.

**Independent Test**: Run sessions with recording disabled, enabled and consented, and enabled and declined.

**Acceptance Scenarios**:

1. **Given** default settings, **When** an interview runs, **Then** nothing is recorded and no consent is requested.
2. **Given** recording is enabled, **When** the candidate consents, **Then** audio is recorded and linked to the session with the consent reference.
3. **Given** recording is enabled, **When** the candidate declines, **Then** the interview continues without recording.
4. **Given** recording fails, **When** the interview is running, **Then** the interview continues and the failure is noted.

### Edge Cases

- Recording fails during the interview: the interview continues and the failure is noted.

## Requirements *(mandatory)*

### Functional Requirements

IDs are unique across the whole POC.

- **FR-031**: Recording MUST be off by default; when enabled it MUST require explicit consent, and store recording ID, session, storage location, status and consent reference.

### Key Entities

- **Recording Metadata** (optional): recording, session, storage location, status, consent reference.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-011**: In 100% of test runs, audio is stored only when recording is enabled and the candidate consented.
