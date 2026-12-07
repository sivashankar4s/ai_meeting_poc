# Tasks: Adaptive Voice Interview

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/interview.md](contracts/interview.md), [quickstart.md](quickstart.md); shared [data model](../000-overview/data-model.md), [API](../000-overview/contracts/api.md), [evaluation schema](../000-overview/contracts/evaluation-schema.md), [room](../000-overview/contracts/room-events.md), [providers](../000-overview/contracts/providers.md), [research](../000-overview/research.md)

**Requires**: features 001 and 002 (built; real Deepgram checks of 002 still open). Services run natively with `scripts/start.ps1`.

**Tests**: Included, as the constitution requires. Automated tests use fake providers and need no key.

**Citations**: "data-model.md `Entity.field`" means the definition in the [shared data model](../000-overview/data-model.md), narrowed where stated by [this feature's data model](data-model.md).

**Needs from a person**: `LLM_API_KEY` (Anthropic) for T019 and T040; `TTS_API_KEY` and `STT_API_KEY` (Deepgram) for T040; five real questions with expected concepts for T039.

**For Claude code**: load the `claude-api` skill before writing T017.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Add `anthropic` to `backend/pyproject.toml` and run `uv sync` (the Deepgram plugin is already installed)
- [X] T002 [P] Add `LLM_PROVIDER` (`anthropic` or `fake`, default `fake`), `LLM_MODEL` (default `claude-opus-5-5`), `LLM_API_KEY`, `TTS_PROVIDER` (`deepgram` or `fake`, default `fake`), `TTS_VOICE` (default `aura-2-andromeda-en`), `TTS_API_KEY` to `.env.example`, `.env` and `backend/app/config/settings.py` (`SecretStr`, startup fails clearly when a needed key is missing)

## Phase 2: Foundational (blocks the story)

- [X] T003 Spike in `backend/spikes/` with fake STT and a fake TTS: confirm `session.say()` plays to the browser from an `AgentSession` with no LLM, also when called from `on_user_turn_completed` before `StopResponse`; the spoken text appears on `lk.transcription`; interruptions can be disabled; a TTS error can be caught without closing the session. Record in `specs/003-adaptive-voice-interview/research.md`; **stop and report if speaking under application control is not possible**
- [X] T004 Add `AnswerEvaluation` to `backend/app/persistence/models.py`: data-model.md `AnswerEvaluation.answer_turn_ids`, `AnswerEvaluation.is_followup`, `AnswerEvaluation.assessment`, `AnswerEvaluation.demonstrated_concepts`, `AnswerEvaluation.missing_concepts`, `AnswerEvaluation.rationale`, `AnswerEvaluation.confidence`, `AnswerEvaluation.proposed_action`, `AnswerEvaluation.applied_action`, `AnswerEvaluation.follow_up_question`, `AnswerEvaluation.model`, `AnswerEvaluation.error` (no transcript text copied)
- [X] T005 Add `QuestionProgress` and `TurnLatency` to `backend/app/persistence/models.py`: data-model.md `QuestionProgress.status`, `QuestionProgress.followups_used`, `QuestionProgress.repeats_used`, `TurnLatency.speech_end_to_audio_ms`; start filling `ConversationTurn.question_id`
- [X] T006 Create Alembic migration `0003` in `backend/app/persistence/migrations/versions/`; apply and run `alembic check`

**Checkpoint**: spike passed, tables exist, all earlier tests pass.

## Phase 3: User Story 1 - Adaptive voice interview (MVP)

**Goal**: the interviewer greets, asks by voice and text, evaluates each answer, follows up at most once, and ends correctly.

**Independent Test**: [quickstart.md](quickstart.md); the full flow also runs with fake providers.

### Tests (write first and see them fail)

- [X] T007 [P] [US1] Tests in `backend/tests/unit/test_rules.py` for every next-step rule in the shared data model, including a rejected second follow-up, a follow-up with no text, repeats exhausted, and never exceeding `question_count` (SC-007)
- [X] T008 [P] [US1] Tests in `backend/tests/unit/test_interview_lifecycle.py`: JOINED to IN_PROGRESS, both COMPLETED reasons, end by candidate, failure, final states unchanged
- [X] T009 [P] [US1] Tests in `backend/tests/unit/test_evaluator.py`: schema checks from the evaluation schema contract; timeout, invalid output and refusal each retried once then NOT_ASSESSED; input holds only the listed fields; a candidate answer containing instructions is passed as data
- [X] T010 [P] [US1] Tests in `backend/tests/unit/test_interview_loop.py` with a fake clock, evaluator and speaker: greeting then first question; strong, partial, incorrect and silent answers; speech resuming cancels and merges the answer; time expiry while speaking; silence timer paused while the candidate is disconnected
- [X] T011 [P] [US1] Contract tests in `backend/tests/contract/test_evaluations_api.py` for POST `/sessions/{id}/evaluations` and `start`, and `current_question` in GET status without expected concepts
- [X] T012 [P] [US1] Frontend tests in `frontend/tests/question.test.tsx`: current question and progress shown, `tts_failed` offers retry, spoken lines appear once in the transcript, end states shown

### Rules and evaluator (usable on saved text, before voice)

- [X] T013 [P] [US1] Implement next-step rules as pure functions in `backend/app/sessions/rules.py`
- [X] T014 [P] [US1] Add `start`, `complete(reason)` and unrecoverable failure to `backend/app/sessions/lifecycle.py`
- [X] T015 [P] [US1] Implement the input and output models and post-parse checks in `backend/app/evaluation/schema.py`, and the prompt in `backend/app/evaluation/prompt.py`, following the evaluation schema contract (FR-029)
- [X] T016 [P] [US1] Implement the LLM adapter interface and a deterministic fake with timeout and invalid-output modes in `backend/app/ai/llm/__init__.py` and `backend/app/ai/llm/fake.py`
- [X] T017 [US1] Implement `backend/app/ai/llm/anthropic.py` per shared research section 5: `messages.parse` with the output model, explicit effort, bounded `max_tokens`, SDK retries off, 8 s timeout, `stop_reason` checked, tokens and answering model returned; confirm whether server-side refusal fallback works with `parse` and record the result in `research.md`
- [X] T018 [US1] Implement the evaluator service in `backend/app/evaluation/service.py` (one retry, store `AnswerEvaluation`, record one LLM usage row per attempt) and POST `/sessions/{id}/evaluations` in `backend/app/api/evaluations.py`; register it in `backend/app/main.py`
- [ ] T019 [US1] With a real key, post strong, partial, wrong and empty sample answers from `backend/tests/data/sample_answers.yaml` and record assessments, latency and tokens in `docs/m3-results.md`

### Voice and interview loop

- [X] T020 [P] [US1] Implement TTS adapters in `backend/app/ai/tts/__init__.py`, `deepgram.py` and `fake.py` (audible tone, with a failure mode)
- [X] T021 [US1] Implement the loop in `backend/app/agents/interview.py`, independent of LiveKit: greeting, questions in order, answer collection and merging, evaluation, rules, closing; store GREETING, QUESTION, FOLLOWUP, REPEAT_REQUEST and CLOSING turns and `QuestionProgress`
- [X] T022 [US1] Add the duration timer and the 20 s silence timer in `backend/app/agents/interview.py` (silence ends as NOT_DEMONSTRATED with no LLM call; unasked questions stay NOT_ASKED)
- [X] T023 [US1] Connect the loop to LiveKit in `backend/app/agents/transcription.py` and `backend/app/agents/worker.py`: audio output on, `session.say` with interruptions off, publish `state`, `question`, `repeat_request` events; replace the greeting clip with the spoken greeting; keep presence and `mic_detected`; finish cleanly when the API ends the session
- [X] T024 [US1] Record TTS usage (characters, latency) and `TurnLatency` in `backend/app/agents/interview.py` and `backend/app/telemetry/usage.py`
- [X] T025 [US1] Handle failures in `backend/app/agents/interview.py`: TTS at most 2 retries then `tts_failed` with text and the `retry_speech` RPC; STT loss that cannot be recovered fails the session; every failure recorded (FR-019)
- [X] T026 [US1] Add POST `/sessions/{id}/start` and `current_question` to `backend/app/api/sessions.py`

### Frontend

- [X] T027 [P] [US1] Handle `state`, `question` and `tts_failed` events and the `retry_speech` RPC in `frontend/src/services/room.ts`, `frontend/src/types/session.ts` and `frontend/src/pages/joinMachine.ts`
- [X] T028 [US1] Implement `frontend/src/components/InterviewRoom/QuestionView.tsx` (question text, "2 of 5", follow-up label, retry button) and show it in `InterviewRoom.tsx`
- [X] T029 [US1] Avoid duplicate lines: spoken interviewer text now arrives on `lk.transcription`, so stop adding `repeat_request` text to the transcript in `frontend/src/pages/joinMachine.ts` except when speech failed
- [X] T030 [US1] Rename the leave button to end the interview and show completion and failure messages by end reason in `frontend/src/components/InterviewControls/InterviewControls.tsx` and `frontend/src/pages/joinMachine.ts`

### Questions

- [X] T031 [P] [US1] Make `backend/app/seed.py` able to update an existing profile's questions (it currently only inserts); sessions keep their own snapshot

**Checkpoint**: T007-T012 pass; a full interview completes in the browser with fake providers.

## Phase 4: Polish

- [X] T032 [P] Add `backend/app/evaluation/run_check.py` that reports follow-up limit violations, turn latency p90 and completion state across sessions
- [X] T033 [P] Update `README.md`: LLM and TTS settings, and that answers are sent to Anthropic and text to Deepgram
- [X] T034 [P] Check that no key or expected concept reaches API responses used by the browser, room events or `frontend/dist/`
- [X] T035 Run the fake-provider rows of [quickstart.md](quickstart.md) in a browser: full run, follow-up limit, silence, end early, 1-minute limit, LLM and TTS failure
- [X] T036 Run 10 full interviews with fake providers and record completion (SC-002) in `docs/m3-results.md`
- [X] T037 Delete `backend/spikes/` and mark untested items in `docs/m3-results.md`
- [X] T038 [P] Update the shared room contract in `specs/000-overview/contracts/room-events.md` with any change found during implementation
- [ ] T039 A competency lead supplies five questions with expected concepts; replace the PLACEHOLDER entries in `backend/app/config/profiles/senior_java.yaml` and reseed
- [ ] T040 With real keys and questions, a person takes the interview; record latency p90 (SC-005), completion and assessment observations in `docs/m3-results.md`

## Dependencies & Execution Order

- Setup → Foundational → Story → Polish. T001 before T017.
- T003 gates T021-T025. T004 and T005 → T006 → tests that need tables (T008-T011).
- T015 and T016 → T018. T017 → T019. T031 → T039.
- T013, T014, T018 and T020 → T021 → T022 → T023 → T024 → T025.
- T027 → T028 → T029 → T030.
- T039 → T040; both need a person and do not block the rest.

## Parallel Opportunities

- Tests: T007-T012.
- Rules and evaluator: T013-T016; TTS adapter T020 and seeder T031 alongside.
- Frontend (T027-T030) beside the loop work.

## Implementation Strategy

First the rules and the evaluator, which are testable without audio; then the voice loop on
fake providers; then real keys and real questions. With no keys at all, everything except
T019, T039 and T040 can be completed, but assessment quality and response time stay unproven.

## Implementation Notes (2026-12-07)

- Open: T019 (Anthropic key), T039 (real questions), T040 (real interview).
- T017: `beta.messages.parse` with `fallbacks="default"` and structured output was checked against a mock server only; confirm with a real call in T019.
- T023: the greeting clip is no longer played; the interviewer speaks through text-to-speech.
- T036: 10 of 10 stand-in interviews completed; no limit violations.
