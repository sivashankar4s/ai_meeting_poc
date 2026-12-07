# Implementation Plan: Join a Live Interview Room

**Branch**: `001-join-interview-room` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

A React page shows the AI notice, gets microphone permission, obtains a short-lived token from
FastAPI and joins a LiveKit room, into which a Python agent is dispatched. The agent plays a
greeting clip and confirms it hears the candidate. This is milestone M1 and also sets up the
project skeleton.

## Technical Context

**Language/Version**: Python 3.13; TypeScript 5.x on Node 22
**Primary Dependencies**: livekit-agents 1.9, livekit-api 2.0, FastAPI, SQLAlchemy 2, Alembic; React 19, Vite 8, livekit-client 2.x
**Storage**: PostgreSQL 16
**Testing**: pytest, Vitest; manual audio checks
**Target Platform**: local Windows with Docker Desktop; desktop browser
**Project Type**: web application plus agent worker
**Performance Goals**: greeting audible within 1 minute of opening the app
**Constraints**: localhost only; secrets on the backend
**Scale/Scope**: one session at a time

Note on SC-001: the spec says "first question". No questions exist in this feature, so the
greeting is measured here and the criterion is re-checked in feature 003.

## Constitution Check

| Principle | This feature | Pre | Post |
|---|---|---|---|
| I Deterministic control | State changes only through application rules | Pass | Pass |
| II Swappable providers | No AI providers used | n/a | n/a |
| III Measure everything | No provider calls; session logging in place | Pass | Pass |
| IV Fair assessment | No assessment | n/a | n/a |
| V Privacy and secrets | Notice and consent; secrets server-side; no recording | Pass | Pass |
| VI Layer by layer | Media transport only | Pass | Pass |

## Project Structure

Documents: `research.md`, `data-model.md`, `contracts/join.md`, `quickstart.md` in this folder.

```text
backend/app/
├── main.py, seed.py
├── api/            # profiles, sessions
├── sessions/       # lifecycle, token and dispatch
├── agents/         # worker, presence, greeting clip
├── persistence/    # models, migrations
├── telemetry/      # structured logging
└── config/         # settings, sample profile
backend/tests/{unit,integration,contract}/
frontend/src/
├── pages/          # create and join
├── components/{InterviewRoom,InterviewControls}/
├── services/       # API and room client
└── types/
docker-compose.yml, .env.example, .gitignore, README.md
```

**Structure Decision**: first slice of the [shared structure](../000-overview/plan.md).

## Order of work

1. Spike: local LiveKit, agent dispatch, audio both ways on this machine (highest risk).
2. Skeleton, database, session API and tokens with tests.
3. Agent presence, greeting, microphone detection, timeouts.
4. Browser screens and error states.
5. Run [quickstart.md](quickstart.md).

## Risks

- WebRTC through Docker on Windows is unconfirmed; fallback is the native server.
- Several agent APIs are unconfirmed (see [research.md](research.md)); the spike settles them.
- Docker Desktop was not running when last checked.

## Complexity Tracking

No violations.
