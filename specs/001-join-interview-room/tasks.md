# Tasks: Join a Live Interview Room

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/join.md](contracts/join.md), [quickstart.md](quickstart.md), shared [data model](../000-overview/data-model.md) and [API](../000-overview/contracts/api.md)

**Tests**: Included, because the constitution requires a test of each story's acceptance scenarios.

**Citations**: "data-model.md `Entity.field`" means the definition in the [shared data model](../000-overview/data-model.md), narrowed where stated by [this feature's data model](data-model.md).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Create the directory layout in plan.md "Project Structure" (with `__init__.py` files under `backend/app/` and `backend/tests/{unit,integration,contract}/`) and a root `.gitignore` excluding `.env`, `node_modules/`, `.venv/`, `dist/`, `__pycache__/`
- [X] T002 [P] Create `backend/pyproject.toml` (uv, Python 3.13) with livekit-agents 1.9, livekit-api 2.0, fastapi, uvicorn, sqlalchemy[asyncio] 2, asyncpg, alembic, pydantic-settings, pyyaml; dev: pytest, pytest-asyncio, httpx, ruff
- [X] T003 [P] Scaffold `frontend/` with Vite, React 19, TypeScript 5.x, livekit-client 2.x, Vitest and Testing Library; in `frontend/vite.config.ts` bind 127.0.0.1 and proxy `/api` to port 8000
- [X] T004 [P] Create `docker-compose.yml` with PostgreSQL 16 and a LiveKit server in dev mode, all published ports bound to 127.0.0.1
- [X] T005 [P] Create `.env.example` with `LIVEKIT_URL`, `LIVEKIT_API_KEY=devkey`, `LIVEKIT_API_SECRET=secret`, `DATABASE_URL`, `APP_BASE_URL`

## Phase 2: Foundational (blocks the story)

- [X] T006 Spike (research.md 1-4): with throwaway code in `backend/spikes/`, prove on this machine that token dispatch starts an `interviewer` agent, the browser hears a clip published by the agent, and the agent receives microphone audio. Confirm the frame push method, resampling, participant disconnect event names and how to keep the job alive for 60 s. If Docker media fails, switch to the native `livekit-server --dev` and update `docker-compose.yml`. Record results in `specs/001-join-interview-room/research.md`; **stop and report if audio cannot flow**
- [X] T007 [P] Implement settings in `backend/app/config/settings.py`; startup fails with a clear message when a required value is missing; secrets use `SecretStr`
- [X] T008 [P] Implement JSON-line logging in `backend/app/telemetry/logging.py` with `session_id`, `event`, UTC time; never log tokens or keys (FR-026)
- [X] T009 Implement models in `backend/app/persistence/models.py` and `backend/app/persistence/db.py`: data-model.md `RoleProfile.duration_minutes`, `RoleProfile.question_count`, `RoleProfile.max_followups_per_question`, `Question.position`, `Question.expected_concepts`, `InterviewSession.room_name`, `InterviewSession.status` (values from the shared state table), `InterviewSession.end_reason`, `InterviewSession.profile_snapshot`, `InterviewSession.consent_ai_at`, `InterviewSession.candidate_ref` (length rule in feature data-model.md "Validation"); UUID ids and `timestamptz`
- [X] T010 Add Alembic setup and the first migration in `backend/app/persistence/migrations/`
- [X] T011 [P] Add the sample Senior Java Developer profile (requirement values: 8 years, 5 topics, 10 minutes, 5 questions, 1 follow-up) in `backend/app/config/profiles/senior_java.yaml` with 5 questions clearly marked PLACEHOLDER, each satisfying data-model.md `Question.expected_concepts`
- [X] T012 Implement an idempotent seeder in `backend/app/seed.py` that rejects a profile with fewer questions than data-model.md `RoleProfile.question_count`
- [X] T013 Create the FastAPI app in `backend/app/main.py` with `/api/v1` routing, the shared error body from the API contract, and CORS limited to `APP_BASE_URL`
- [X] T014 [P] Create test fixtures in `backend/tests/conftest.py`: a disposable PostgreSQL test database and a fake LiveKit API client

**Checkpoint**: audio proven, database migrated and seeded, API starts.

## Phase 3: User Story 1 - Join a live interview room (P1, MVP)

**Goal**: candidate accepts the notice, joins the room, and the AI participant and candidate hear each other.

**Independent Test**: run [quickstart.md](quickstart.md); no STT, LLM or TTS keys needed.

### Tests (write first and see them fail)

- [X] T015 [P] [US1] Contract tests in `backend/tests/contract/test_sessions_api.py` for profiles, create, join, status and end, including every error in contracts/join.md and that no response contains the API secret
- [X] T016 [P] [US1] Unit tests in `backend/tests/unit/test_lifecycle.py` for each transition in feature data-model.md "Transitions used here" and rejection of changes to final states
- [X] T017 [P] [US1] Unit tests in `backend/tests/unit/test_tokens.py`: 10-minute validity, single room, identity `candidate-<session id>`, publish limited to microphone and data, dispatch to `interviewer`
- [X] T018 [P] [US1] Unit tests in `backend/tests/unit/test_presence.py` with a fake clock: join marks JOINED; reconnect within 60 s keeps state; expiry gives FAILED `connection_lost`
- [X] T019 [P] [US1] Screen-state tests in `frontend/tests/joinFlow.test.tsx` for every state in contracts/join.md, including that a denied microphone never calls `join` and that 20 s without an agent reports `agent_unavailable`

### Backend

- [X] T020 [US1] Implement conditional-update transitions in `backend/app/sessions/lifecycle.py`, setting data-model.md `InterviewSession.status`, `InterviewSession.end_reason`, `InterviewSession.joined_at` (add `ended_at` and `duration_seconds` on final states)
- [X] T021 [US1] Implement session creation in `backend/app/sessions/service.py`: store `profile_snapshot`, generate unique `room_name`, validate data-model.md `InterviewSession.candidate_ref`
- [X] T022 [US1] Implement token and dispatch in `backend/app/sessions/livekit.py` per research.md 1 and 5, creating a dispatch only if the room already exists without an agent
- [X] T023 [P] [US1] Implement GET `/profiles` in `backend/app/api/profiles.py`
- [X] T024 [US1] Implement create, join, status and end in `backend/app/api/sessions.py` per the API contract and contracts/join.md: consent required and stored in data-model.md `InterviewSession.consent_ai_at`; `agent_unavailable` gives FAILED; repeated `end` is harmless; `end` closes the room; register routes in `backend/app/main.py`

### Agent

- [X] T025 [P] [US1] Add a short greeting clip at `backend/app/agents/assets/greeting.wav` (self-recorded or locally generated, no third-party licence) and a loader/player in `backend/app/agents/audio.py`
- [X] T026 [US1] Implement presence and the 60 s grace timer in `backend/app/agents/presence.py` using the events confirmed in T006
- [X] T027 [US1] Implement the worker in `backend/app/agents/worker.py`: `AgentServer`, agent name `interviewer`, mark JOINED, publish `state`, play the greeting, send `mic_detected` once on speech-level audio (threshold constant in `audio.py`), apply presence rules, log events. If the session is already final, leave the room

### Frontend

- [X] T028 [P] [US1] Define types in `frontend/src/types/session.ts` and the API client in `frontend/src/services/api.ts`
- [X] T029 [P] [US1] Implement the room client in `frontend/src/services/room.ts`: connect, publish microphone, play remote audio (handle browser autoplay blocking with a button), handle `interview.events` and reconnect events
- [X] T030 [US1] Implement the screen-state machine in `frontend/src/pages/joinMachine.ts` per contracts/join.md, with the 20 s agent timeout
- [X] T031 [US1] Implement `frontend/src/pages/JoinPage.tsx` and `frontend/src/App.tsx`: choose profile, enter test identifier, AI-processing notice with consent checkbox (FR-002), microphone request with retry, then join
- [X] T032 [US1] Implement `frontend/src/components/InterviewRoom/InterviewRoom.tsx` and `frontend/src/components/InterviewControls/InterviewControls.tsx`: connection status, reconnect banner, "microphone detected", leave button, and messages for `refused`, `agent_unavailable`, `ended`

**Checkpoint**: tests T015-T019 pass and a person can join and hear the greeting.

## Phase 4: Polish

- [X] T033 [P] Write `README.md` with setup and run commands, and the warning that the POC must not be exposed publicly or used with real candidate data
- [X] T034 [P] Check secrets: build the frontend and search `frontend/dist/` and captured API responses for the API secret (FR-027); add the response check to `backend/tests/contract/test_sessions_api.py` if missing
- [ ] T035 Run every row of [quickstart.md](quickstart.md), time application-open to greeting (target under 1 minute), delete `backend/spikes/`, and record results, including anything not testable on one machine, in `docs/m1-results.md`

## Dependencies & Execution Order

- Phase 1 → Phase 2 → User Story 1 → Polish. T001 before T002-T005.
- T006 needs T002 and T004, and gates all agent and room work.
- T009 → T010 → T012 (also needs T011). T013 needs T007.
- Within the story: tests first; T020 → T021 → T024; T022 → T024; T025 and T026 → T027; T028 and T029 → T030 → T031 → T032.
- Agent and frontend work need T006; the end-to-end checkpoint needs both plus the API.

## Parallel Opportunities

- Setup: T002-T005.
- Foundational: T007, T008, T011, T014.
- Tests: T015-T019 together.
- After tests: backend (T020-T024), agent (T025-T027) and frontend (T028-T032) can proceed side by side.

## Implementation Strategy

This feature has one user story, so it is the MVP. Do the spike first, then build backend,
agent and frontend, and validate with quickstart.md before starting feature 002.

## Implementation Notes (2026-12-04)

- T004: `docker-compose.yml` written but never run; Docker Desktop did not start. Native services used (README).
- T006, T017, T022: dispatch is set when the backend creates the room, not in the token (research.md 7).
- T013: the app is served from `app.asgi:app`.
- T035: open. All rows checked except the short-drop reconnect banner; see `docs/m1-results.md`.

