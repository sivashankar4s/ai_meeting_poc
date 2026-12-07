# AI Mock Interview POC Constitution

## Core Principles

### I. Deterministic Control of the Interview
Application logic owns the interview lifecycle. The LLM may only propose a next action;
the application MUST validate it against configured limits (question count, follow-up
limit, duration) before acting.

### II. Swappable AI Providers
Speech-to-text, LLM and text-to-speech MUST each sit behind their own adapter and be
selected by configuration. Replacing a provider MUST NOT change interview logic.

### III. Measure Everything That Costs or Delays
Every provider call MUST record session ID, turn ID, provider, model, usage, latency and
estimated cost. A feature that calls a provider without recording this is incomplete.

### IV. Fair and Human-Overseen Assessment
Results MUST NOT drive automated hiring or rejection. Transcription errors and accent
variation MUST NOT be scored as knowledge gaps.

### V. Privacy and Secrets
Candidates MUST be told their voice is processed by AI services. Recording is off by
default and requires explicit consent. Provider keys and media server secrets stay on the
backend. Only synthetic or approved test data is used.

### VI. Build Layer by Layer, Keep It Small
Each layer (media transport, transcription, evaluation, voice) MUST be verifiable on its
own before being combined. The POC stays independent of the production platform and adds
nothing outside the approved scope.

## Technical Constraints

- Frontend: React + TypeScript
- Real-time media: LiveKit; AI voice participant: LiveKit Agents (Python)
- Backend: Python + FastAPI
- Database: PostgreSQL; all timestamps stored in UTC
- Recording storage: S3-compatible, used only when recording is enabled
- Transcript content MUST be stored separately from evaluation results
- STT, LLM and TTS vendors and models are not yet decided

## Development Workflow

- Deliver in milestone order: M1 connectivity, M2 transcription, M3 AI interviewer,
  M4 report and cost, M5 feasibility validation.
- Each user story MUST have a test of its acceptance scenarios before it is considered done.
- LLM responses MUST be schema-validated before use.

## Governance

This constitution takes precedence over other practices for this POC. Changes are recorded
here with a version bump. Plans and reviews MUST check compliance.

**Version**: 1.0.0 | **Ratified**: 2026-12-04 | **Last Amended**: 2026-12-04
