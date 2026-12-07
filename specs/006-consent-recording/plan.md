# Implementation Plan: Optional Recording with Consent

**Branch**: `006-consent-recording` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

When enabled by configuration and consented to on the join screen, the agent records candidate audio, uploads it to S3-compatible storage and stores its metadata. Off by default.

**Requires first**: 001 implemented.

## Technical Context

**Language/Version**: Python 3.13; TypeScript 5.x on Node 22
**Primary Dependencies**: as [shared plan](../000-overview/plan.md), plus an S3 client library
**Storage**: PostgreSQL 16
**Testing**: pytest with fake providers; Vitest; [quickstart.md](quickstart.md)
**Target Platform**: local Windows machine; desktop browser
**Project Type**: web application plus agent worker
**Performance Goals**: recording never delays or interrupts the interview
**Constraints**: localhost only; secrets on the backend
**Scale/Scope**: one session at a time

## Constitution Check

| Principle | This feature | Pre | Post |
|---|---|---|---|
| I Deterministic control | No control effect | n/a | n/a |
| II Swappable providers | Storage endpoint is configuration | Pass | Pass |
| III Measure everything | No AI provider calls | n/a | n/a |
| IV Fair assessment | No assessment | n/a | n/a |
| V Privacy and secrets | Off by default; explicit consent; keys server-side | Pass | Pass |
| VI Layer by layer | Separate, optional | Pass | Pass |

## Project Structure

Documents in this folder: `research.md`, `data-model.md`, `contracts/`, `quickstart.md`.

```text
backend/app/agents/recorder.py
backend/app/persistence/   # RecordingMetadata, storage client
frontend/src/pages/        # consent checkbox
```

**Structure Decision**: extends the [shared structure](../000-overview/plan.md).

## Order of work

1. Setting and consent in the join flow.
2. Recorder and upload.
3. Metadata, failures, report field.

## Risks

- No access control exists, so recordings must be synthetic or approved test audio.
- The local S3 test server is not yet chosen.

## Complexity Tracking

No violations.
