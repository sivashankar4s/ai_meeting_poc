# Tasks: Speech Becomes a Stored Transcript

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/transcription.md](contracts/transcription.md), [quickstart.md](quickstart.md); shared [data model](../000-overview/data-model.md), [API](../000-overview/contracts/api.md), [providers](../000-overview/contracts/providers.md), [room](../000-overview/contracts/room-events.md)

**Requires**: feature 001 (implemented). Services run natively with `scripts/start.ps1`; Docker is not used.

**Tests**: Included, as the constitution requires. Automated tests use the fake provider and need no key.

**Citations**: "data-model.md `Entity.field`" means the definition in the [shared data model](../000-overview/data-model.md), narrowed where stated by [this feature's data model](data-model.md).

**Needs a Deepgram key** (`STT_API_KEY` in `.env`): T006, T028 and T031.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Add `livekit-plugins-deepgram`, `livekit-plugins-silero` and `livekit-plugins-turn-detector` (match the installed livekit-agents 1.9) to `backend/pyproject.toml`; run `uv sync`; download any turn-detector model files and document that step in `README.md`
- [X] T002 [P] Add `STT_PROVIDER` (`deepgram` or `fake`), `STT_MODEL` (default `nova-3`) and `STT_API_KEY` to `.env.example` and `backend/app/config/settings.py` (`SecretStr`); startup fails clearly for an unknown provider, or a missing key when the provider needs one
- [X] T003 [P] Add technical terms per role in `backend/app/config/keyterms.yaml`, keyed by profile name, seeded from the sample profile's topics
- [X] T004 [P] Write the reading script in `backend/tests/audio/script.md`: sentences with the technical terms marked, plus instructions for clear, paused and noisy runs

## Phase 2: Foundational (blocks the story)

- [X] T005 Spike in `backend/spikes/`: with a stub STT, confirm `AgentSession` runs with no LLM; `StopResponse` in `on_user_turn_completed` prevents any reply; the session coexists with the 001 greeting, presence and mic detection; and find whether a transcript confidence value is exposed
- [ ] T006 Extend the spike with Deepgram: interim and final text arrive on `lk.transcription` in the browser, and a 2 s mid-sentence pause stays one turn; record endpointing settings. Record T005 and T006 findings in `specs/002-speech-transcription/research.md`; **stop and report if the no-LLM session is not possible**
- [X] T007 Add `ConversationTurn` to `backend/app/persistence/models.py`: data-model.md `ConversationTurn.sequence`, `ConversationTurn.speaker`, `ConversationTurn.kind`, `ConversationTurn.question_id` (empty in this feature; no foreign-key use yet), `ConversationTurn.stt_confidence`, `ConversationTurn.text`, `ConversationTurn.started_at`, `ConversationTurn.ended_at`
- [X] T008 Add `ProviderUsage` to `backend/app/persistence/models.py`: data-model.md `ProviderUsage.capability`, `ProviderUsage.outcome`, `ProviderUsage.turn_id`, `ProviderUsage.audio_seconds`, `ProviderUsage.latency_ms`, `ProviderUsage.estimated_cost_usd` (left empty until feature 004), `ProviderUsage.attempt`
- [X] T009 Create Alembic migration `0002` in `backend/app/persistence/migrations/versions/`; apply it and run `alembic check`

**Checkpoint**: spike passed, tables exist, all 001 tests still pass.

## Phase 3: User Story 1 - Speech becomes a stored transcript (P1 within this feature, MVP)

**Goal**: the candidate sees their words on screen and each completed turn is stored in order.

**Independent Test**: [quickstart.md](quickstart.md); no LLM or text-to-speech key.

### Tests (write first and see them fail)

- [X] T010 [P] [US1] Tests in `backend/tests/unit/test_turns.py`: sequence is unique and gap-free per session, including concurrent writes; UTC timestamps; empty text stores no ANSWER turn
- [X] T011 [P] [US1] Contract tests in `backend/tests/contract/test_turns_api.py` for POST `/sessions/{id}/turns`: 201 body, 404, 422, and 409 for a final session
- [X] T012 [P] [US1] Tests in `backend/tests/unit/test_unclear.py`: empty or low-confidence text asks to repeat, at most 2 times per prompt, then moves on with nothing scored; counter resets after a clear answer
- [X] T013 [P] [US1] Tests in `backend/tests/unit/test_stt_adapter.py`: factory selects `deepgram` or `fake`; bad configuration fails clearly; key never appears in logs or errors
- [X] T014 [P] [US1] Tests in `backend/tests/unit/test_usage.py`: one STT row per usage report with provider, model, audio seconds, latency and outcome; failures recorded as ERROR
- [X] T015 [P] [US1] Component tests in `frontend/tests/transcript.test.tsx`: interim text is replaced by final text for the same segment, order is preserved, repeat request and `stt_failed` are shown

### Backend

- [X] T016 [P] [US1] Implement the turn repository in `backend/app/persistence/turns.py`, assigning `sequence` safely under concurrency
- [X] T017 [P] [US1] Implement the usage recorder in `backend/app/telemetry/usage.py` (FR-024, FR-026: log session, turn and provider call)
- [X] T018 [US1] Implement POST `/sessions/{id}/turns` in `backend/app/api/turns.py` and register it in `backend/app/main.py`
- [X] T019 [P] [US1] Implement the STT factory, Deepgram adapter (with keyterms) and fake in `backend/app/ai/stt/__init__.py`, `deepgram.py` and `fake.py`; the fake supports a failure mode
- [X] T020 [P] [US1] Implement unclear detection and the repeat counter in `backend/app/agents/unclear.py`; confidence threshold applies only if T005 found a value

### Agent

- [X] T021 [US1] Implement the transcription session in `backend/app/agents/transcription.py`: VAD, turn detection, no automatic reply, store each final turn as speaker CANDIDATE, kind ANSWER, with timestamps; store a REPEAT_REQUEST interviewer turn and publish `repeat_request`
- [X] T022 [US1] Record usage from the STT plugin's `metrics_collected` and end-of-turn delay in `backend/app/agents/transcription.py`
- [X] T023 [US1] Handle STT errors in `backend/app/agents/transcription.py`: at most 2 retries, then publish `error {code:"stt_failed"}`, record ERROR usage, keep the session open and stored turns intact
- [X] T024 [US1] Start the transcription session from `backend/app/agents/worker.py`, keeping 001 behaviour (greeting, presence, `mic_detected`); do not transcribe the interviewer's own audio; flush the last turn when the session ends

### Frontend

- [X] T025 [P] [US1] Handle the `lk.transcription` text stream, `repeat_request` and `error` in `frontend/src/services/room.ts` and `frontend/src/types/session.ts`
- [X] T026 [US1] Implement `frontend/src/components/TranscriptPanel/TranscriptPanel.tsx` and a transcript store in `frontend/src/pages/transcript.ts`
- [X] T027 [US1] Show the panel in `frontend/src/components/InterviewRoom/InterviewRoom.tsx`, keep it visible after the interview ends, and style it in `frontend/src/styles.css`

**Checkpoint**: T010-T015 pass; with the fake provider, turns are stored; 001 checks still pass.

## Phase 4: Polish

- [ ] T028 Run [quickstart.md](quickstart.md) with Deepgram in a real browser: ordering, pause, unclear, provider failure, usage rows
- [X] T029 [P] Add `backend/app/evaluation/accuracy.py` comparing stored turns of a session with `backend/tests/audio/script.md`, reporting accuracy for the marked technical terms
- [X] T030 [P] Update `README.md` with the new settings and the note that candidate audio is sent to Deepgram; check the key is absent from API responses, logs and `frontend/dist/`
- [ ] T031 A person reads the script clear, paused and noisy; run T029, record accuracy (target at least 90% clear), latency and untested items in `docs/m2-results.md`; delete `backend/spikes/`

## Dependencies & Execution Order

- Setup → Foundational → Story → Polish. T001 before T005.
- T005 → T006; both gate the agent tasks (T021-T024).
- T007 and T008 → T009 → T010, T011, T014.
- T016 → T018 and T021; T017 → T022; T019 and T020 → T021.
- T021 → T022 → T023 → T024 (same file or dependent, so sequential).
- T025 → T026 → T027.
- T029 and T004 before T031.

## Parallel Opportunities

- Setup: T002-T004.
- Tests: T010-T015.
- Implementation: T016, T017, T019, T020 and T025.
- Frontend (T025-T027) can proceed beside the agent work.

## Implementation Strategy

One user story, so it is the whole increment. Without a Deepgram key, everything except T006,
T028 and T031 can be built and tested with the fake provider; T006 must still pass before the
feature is considered sound.

## Implementation Notes (2026-12-04)

- Open, needing a Deepgram key: T006, T028, T031. `docs/m2-results.md` records what was not run.
- T001: the `turn-detector` plugin is deprecated and was not kept; `inference.TurnDetector(version="v1-mini")` runs locally.
- T003: key terms are keyed by role.
- T005: confidence is available (research.md 7).
- T020: the 0.5 confidence threshold is untuned.
- T031: `backend/spikes/` already removed.

