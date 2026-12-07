# Implementation Plan: AI-Powered Mock Interview POC

**Branch**: `000-overview` (covers features 001-006) | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

A browser candidate and a Python voice agent meet in a LiveKit room. Speech is transcribed by
streaming STT, each answer is evaluated by an LLM with structured output, an application-owned
state machine picks the next step, and TTS speaks it. Transcript, evaluations and usage are
stored in PostgreSQL and combined into a report with estimated cost. Decisions: [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13; TypeScript 5.x on Node 22
**Primary Dependencies**: LiveKit server, livekit-agents 1.9, livekit-api, FastAPI, SQLAlchemy 2, Alembic, Pydantic 2, anthropic, Deepgram plugin; React 19, Vite, livekit-client
**Storage**: PostgreSQL 16; S3-compatible only when recording is enabled
**Testing**: pytest, pytest-asyncio, Vitest; manual voice scenarios in [quickstart.md](quickstart.md)
**Target Platform**: Local Windows machine with Docker Desktop; desktop browser
**Project Type**: Web application (frontend, API, agent worker)
**Performance Goals**: spoken response within 5 s in at least 90% of turns
**Constraints**: not publicly exposed; secrets server-side; follow-up and duration limits enforced in code
**Scale/Scope**: one interview at a time; 5 questions, 10 minutes

## Constitution Check

| Principle | How the design meets it | Pre-research | Post-design |
|---|---|---|---|
| I Deterministic control | State machine and next-step rules; LLM only proposes | Pass | Pass |
| II Swappable providers | Adapter contract, configuration selection | Pass | Pass |
| III Measure everything | Usage recorder on every call; TurnLatency | Pass | Pass |
| IV Fair assessment | UNCLEAR path, no scoring on failures, prompt rules, no hire decision | Pass | Pass |
| V Privacy and secrets | Consent on join, recording off, keys in backend, localhost only | Pass | Pass |
| VI Layer by layer | Milestone order; fake adapters; offline evaluation endpoint | Pass | Pass |

Note: the constitution lists vendors as undecided. research.md proposes Deepgram and Anthropic
as first adapters; confirm, then amend the constitution if they become fixed.

## Project Structure

```text
specs/000-overview/            shared plan, research, data-model, quickstart, contracts/
specs/001-... to 006-.../       one spec per feature

backend/
├── app/
│   ├── api/           # FastAPI routes
│   ├── sessions/      # lifecycle, state machine, next-step rules
│   ├── agents/        # LiveKit worker and interview loop
│   ├── ai/{stt,llm,tts}/
│   ├── evaluation/    # prompt, schema, model comparison
│   ├── persistence/   # models, repositories, migrations
│   ├── telemetry/     # usage, cost, logging
│   └── config/        # settings, pricing.yaml, profiles
└── tests/{unit,integration,contract}/

frontend/
├── src/{components,pages,services,types}/
└── tests/

docs/                  # feasibility report
docker-compose.yml
.env.example
```

**Structure Decision**: follows requirement section 19, except tests live inside `backend/` and
`frontend/` so each runs with its own tooling.

## Delivery Order

| Milestone | Stories | Done when |
|---|---|---|
| M1 Connectivity | 1 | two-way audio in the room |
| M2 Transcription | 2 | ordered transcript persisted |
| M3 AI interviewer | 3 (evaluator first on saved text, then voice) | full voice interview |
| M4 Report and cost | 4 | report with cost split |
| M5 Feasibility | 5 | comparison and `docs/feasibility.md` |
| Optional | 6 | consented recording |

Usage recording is built with each adapter in M2 and M3, not deferred to M4.

## Risks and Open Inputs

- Five questions with expected concepts are needed from a competency lead before M3.
- A competency-lead-labelled answer set is needed for SC-006 in M5.
- WebRTC through Docker on Windows may need the fallback in research.md.
- The 5 s latency target may not be met with the advanced model; the comparison will show it.

## Complexity Tracking

No constitution violations.
