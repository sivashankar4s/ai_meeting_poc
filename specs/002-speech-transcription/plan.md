# Implementation Plan: Speech Becomes a Stored Transcript

**Branch**: `002-speech-transcription` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

The agent runs candidate audio through voice activity detection, turn detection and streaming speech-to-text. Interim and final text appear in the browser; each completed turn is stored in order. This is milestone M2 and introduces the provider adapter and usage recorder.

**Requires first**: 001 implemented.

## Technical Context

**Language/Version**: Python 3.13; TypeScript 5.x on Node 22
**Primary Dependencies**: as [shared plan](../000-overview/plan.md), plus livekit-plugins-deepgram, livekit-plugins-silero, LiveKit turn detector
**Storage**: PostgreSQL 16
**Testing**: pytest with fake providers; Vitest; [quickstart.md](quickstart.md)
**Target Platform**: local Windows machine; desktop browser
**Project Type**: web application plus agent worker
**Performance Goals**: final text stored promptly after end of turn; at least 90% technical-term accuracy on clear speech (SC-004)
**Constraints**: localhost only; secrets on the backend
**Scale/Scope**: one session at a time

## Constitution Check

| Principle | This feature | Pre | Post |
|---|---|---|---|
| I Deterministic control | No LLM; fixed rules for repeats | Pass | Pass |
| II Swappable providers | STT adapter plus fake | Pass | Pass |
| III Measure everything | Usage row per STT call, built here | Pass | Pass |
| IV Fair assessment | Unclear speech is never scored | Pass | Pass |
| V Privacy and secrets | Transcript only; no audio kept | Pass | Pass |
| VI Layer by layer | Verifiable with no LLM or TTS | Pass | Pass |

## Project Structure

Documents in this folder: `research.md`, `data-model.md`, `contracts/`, `quickstart.md`.

```text
backend/app/
├── ai/stt/            # factory, deepgram, fake
├── agents/            # session setup, turn handling, repeat counter
├── persistence/       # ConversationTurn, ProviderUsage, migration
├── telemetry/         # usage recorder
└── config/keyterms.yaml
frontend/src/components/TranscriptPanel/
```

**Structure Decision**: extends the [shared structure](../000-overview/plan.md).

## Order of work

1. Spike: AgentSession with STT and no LLM; interim text in the browser; check for a confidence value.
2. Tables, usage recorder, turn repository.
3. STT adapter, turn handling, unclear handling.
4. Transcript panel.
5. Accuracy script and quickstart.

## Risks

- Running without an LLM and obtaining transcript confidence are both unconfirmed.
- Pauses may split one answer into several turns; endpointing needs tuning.
- Needs a Deepgram key.

## Complexity Tracking

No violations.
