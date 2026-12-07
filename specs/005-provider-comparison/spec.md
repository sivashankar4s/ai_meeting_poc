# Feature Specification: Compare providers and judge feasibility

**Feature Branch**: `005-provider-comparison`

**Created**: 2026-12-04

**Status**: Draft

**Priority**: P5  
**Depends on**: 003, 004  
**Overview**: [POC overview](../000-overview/spec.md)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Compare providers and judge feasibility (Priority: P5)

A reviewer changes provider or model settings, repeats the same sample interview or answers,
and compares accuracy, latency, assessment quality and cost.

**Why this priority**: It turns a working demo into a feasibility decision.

**Independent Test**: Run the same saved answers through two model tiers and compare the outputs.

**Acceptance Scenarios**:

1. **Given** a different provider is configured, **When** an interview runs, **Then** it behaves the same way with no change to the application.
2. **Given** a fixed set of sample answers, **When** run against two LLM tiers, **Then** assessments, latency and cost can be compared side by side.
3. **Given** completed test runs, **When** findings are compiled, **Then** a feasibility report covers the topics in FR-030.

### Edge Cases

- Configured provider is unknown or its key is missing: startup fails with a clear message.
- A model fails or returns invalid output during comparison: it is recorded as a failure and the run continues.

## Requirements *(mandatory)*

### Functional Requirements

IDs are unique across the whole POC.

- **FR-028**: Speech-to-text, LLM and text-to-speech providers and models MUST be changeable through configuration.
- **FR-030**: The POC MUST deliver a feasibility report covering media integration, transcription accuracy, evaluation quality and consistency, voice quality and latency, end-to-end response time, cost per interview, optimization opportunities, and limitations with production recommendations.

### Key Entities

- **Provider Usage**: session and turn, provider, model, capability, tokens, audio duration or characters, latency, estimated cost, outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-006**: The assessment agrees with a competency lead's judgement for at least 80% of a sample answer set covering correct, partially correct, incorrect and incomplete answers.
- **SC-009**: At least two LLM model tiers are compared on identical answers, and a cost breakdown for a 10-minute interview is documented with pricing assumptions.

## Assumptions

- The targets in SC-001, SC-002, SC-004, SC-005 and SC-006 are proposed defaults; the source document asks for measurement but sets no thresholds.
- Speech-to-text, LLM and text-to-speech vendors will be chosen during planning.
