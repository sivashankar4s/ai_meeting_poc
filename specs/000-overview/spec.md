# POC Overview: AI-Powered Mock Interview

**Feature Branch**: `000-overview` (shared context, not a feature to implement)

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "Create specs based on requirement.md" (POC Technical Requirements & Development Specification, v1.0 draft)

Mock interviews currently depend on competency leads who have limited availability. This
POC tests whether the repeatable parts of a technical interview can be run by an AI
interviewer by voice, with humans keeping oversight of assessment quality, and what one
such interview costs.

**Actors**: Candidate (takes the interview), Reviewer (competency lead who reads reports
and compares providers), AI Interviewer (automated participant).

## Clarifications

### Session 2026-12-04

- Q: Who can see transcripts and reports? → A: No access check in the POC; it runs locally with synthetic test data only.
- Q: How is a time-limit ending recorded? → A: State is COMPLETED with an end reason; unasked questions are marked not asked.
- Q: Is recording in scope? → A: Yes, optional audio recording, off by default, only with explicit consent.

### Session 2026-12-08

- Q: Can the scope be extended with video and an interviewer avatar? → A: Yes (feature 007): an animated character drawn in the browser, and a required camera whose video is only shown to the candidate.

## Features

| Spec | Title | Priority | Depends on | Requirements |
|---|---|---|---|---|
| [001-join-interview-room](../001-join-interview-room/spec.md) | Join a live interview room | P1 | None | FR-001, FR-002, FR-003, FR-004, FR-005, FR-018, FR-026, FR-027 |
| [002-speech-transcription](../002-speech-transcription/spec.md) | Speech becomes a stored transcript | P2 | 001 | FR-006, FR-007, FR-008, FR-009 |
| [003-adaptive-voice-interview](../003-adaptive-voice-interview/spec.md) | Adaptive voice interview | P3 | 001, 002 | FR-010, FR-011, FR-012, FR-013, FR-014, FR-015, FR-016, FR-017, FR-019, FR-029 |
| [004-interview-report-cost](../004-interview-report-cost/spec.md) | Interview report with usage and cost | P4 | 001, 002, 003 | FR-020, FR-021, FR-022, FR-023, FR-024, FR-025 |
| [005-provider-comparison](../005-provider-comparison/spec.md) | Compare providers and judge feasibility | P5 | 003, 004 | FR-028, FR-030 |
| [006-consent-recording](../006-consent-recording/spec.md) | Optional recording with consent | P6 | 001 | FR-031 |
| [007-video-avatar-interview](../007-video-avatar-interview/spec.md) | Video interview with an animated interviewer | P7 | 001, 003 | FR-032 to FR-040 |

## Cross-feature rules

- Session states are defined in FR-015 (feature 003); feature 001 already uses CREATED and JOINED.
- Provider adapters (FR-028) and usage capture (FR-024) are built along with each provider in features 002 and 003, although they are specified in 005 and 004.
- SC-010 (failure handling) applies to the failure cases listed in features 001, 002 and 003.

## Shared design

[plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/), [quickstart](quickstart.md)

## Out of Scope

Resume parsing; client-specific expectation management; candidate preparation plans;
organization-level user management; HRMS/ATS integration; multiple interviewers or
candidates; advanced video integrity monitoring; automated hiring or rejection decisions;
production-grade analytics and reporting; model fine-tuning.
