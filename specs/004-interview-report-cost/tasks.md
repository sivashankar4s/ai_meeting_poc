# Tasks: Interview Report with Usage and Cost

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/report.md](contracts/report.md), [quickstart.md](quickstart.md); shared [data model](../000-overview/data-model.md), [API](../000-overview/contracts/api.md) ("Report body"), [research](../000-overview/research.md) section 5

**Requires**: features 001-003 (built; their real-provider checks are still open).

**Tests**: Included, as the constitution requires. They use seeded data and need no key.

**Citations**: "data-model.md `Entity.field`" means the definition in the [shared data model](../000-overview/data-model.md), narrowed where stated by [this feature's data model](data-model.md).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 [P] Create `backend/app/config/pricing.yaml` in the format in this feature's data-model.md (USD, `as_of`, source URL): LLM input, output and cache-read prices for `claude-opus-5-5` and `claude-haiku-5-5` (check current values with the `claude-api` skill), plus any model a refusal fallback can return, or leave that model out so its cost shows as unknown; stand-in providers priced 0 and marked `stand_in: true`
- [X] T002 Add Deepgram prices for the configured STT model (per audio minute) and TTS voice model (per 1,000 characters) to `backend/app/config/pricing.yaml`, read from Deepgram's public pricing page with URL and date; if a value cannot be confirmed, omit it (never guess). Record in `research.md` the billing basis, including whether candidate audio during interviewer speech is sent to speech-to-text

## Phase 2: Foundational (blocks the story)

- [X] T003 Add data-model.md `ProviderUsage.price_as_of` to `backend/app/persistence/models.py` and create Alembic migration `0004`; apply and run `alembic check`

**Checkpoint**: prices recorded, column exists, earlier tests pass.

## Phase 3: User Story 1 - Interview report with usage and cost (MVP)

**Goal**: after an interview, a reviewer retrieves what was asked and answered, how it was assessed and what it cost.

**Independent Test**: [quickstart.md](quickstart.md), using a stored session.

### Tests (write first and see them fail)

- [X] T004 [P] [US1] Tests in `backend/tests/unit/test_pricing.py`: decimal cost for each unit type; missing price, missing units and unknown model give unknown, never zero; a failed attempt with no reported units is unknown
- [X] T005 [P] [US1] Tests in `backend/tests/unit/test_report.py` from seeded sessions (completed, ended early, failed, nothing asked): every FR-022 item; NOT_ASKED and NOT_ASSESSED shown as such; follow-ups and merged answers linked to the right question; totals equal the sum of usage rows; `cost_complete` false when any cost is unknown; latency p90
- [X] T006 [P] [US1] Contract tests in `backend/tests/contract/test_report_api.py`: body per the contracts, 404 unknown, 409 while not final, no keys in the response
- [X] T007 [P] [US1] Frontend tests in `frontend/tests/report.test.tsx`: STT, LLM and TTS shown separately with a total, unknown cost labelled, not-for-hiring notice, empty and error states

### Cost

- [X] T008 [US1] Implement price loading and cost calculation in `backend/app/telemetry/pricing.py` with `Decimal`, per data-model.md `ProviderUsage.estimated_cost_usd`, `ProviderUsage.capability`, `ProviderUsage.input_tokens`, `ProviderUsage.output_tokens`, `ProviderUsage.cache_read_tokens`, `ProviderUsage.audio_seconds`, `ProviderUsage.characters`; STT is priced by audio, TTS by characters
- [X] T009 [US1] Set cost and price date when a row is written in `backend/app/telemetry/usage.py` (data-model.md `ProviderUsage.outcome`, `ProviderUsage.attempt` rows included)
- [X] T010 [US1] Add a recompute command in `backend/app/telemetry/recompute.py` (`uv run python -m app.telemetry.recompute [--session ID]`) for rows written before prices existed or after prices change

### Report

- [X] T011 [US1] Build the report in `backend/app/sessions/report.py` from the session snapshot, `ConversationTurn`, `AnswerEvaluation`, `QuestionProgress`, `ProviderUsage` and `TurnLatency`, keeping transcript text and evaluations separate and linked by ID (FR-021); include `assumptions[]` (self-hosted infrastructure excluded, estimates not invoices, stand-in providers used, cancelled evaluations have unknown cost), `failures[]` and `notice`
- [X] T012 [US1] Implement GET `/sessions/{id}/report` in `backend/app/api/report.py` and register it in `backend/app/main.py`

### Page

- [X] T013 [P] [US1] Add report types and `report(id)` to `frontend/src/types/report.ts` and `frontend/src/services/api.ts`
- [X] T014 [US1] Implement `frontend/src/pages/ReportPage.tsx` (session summary, questions with answers and assessments, transcript, cost table, latency, assumptions) and styles in `frontend/src/styles.css`
- [X] T015 [US1] Open the page at `/report/<session id>` from `frontend/src/App.tsx` without a router library, and show the session ID with a "View report" link when an interview has ended in `frontend/src/components/InterviewRoom/InterviewRoom.tsx` and `frontend/src/pages/joinMachine.ts`

**Checkpoint**: T004-T007 pass; a stand-in interview ends with a viewable report.

## Phase 4: Polish

- [X] T016 [P] Update `README.md`: how to view a report, edit prices and recompute, and that anyone with access to the machine can open any report
- [X] T017 Run [quickstart.md](quickstart.md) in a browser: complete, ended early, failed, in progress, missing price
- [X] T018 Reconcile one session: usage rows against report totals and the `provider_call` lines in the agent log (SC-008); record in `docs/m4-results.md`
- [X] T019 Write the 10-minute cost estimate in `docs/m4-results.md` from `pricing.yaml` with stated assumptions (calls, tokens, audio minutes, characters), clearly marked as an estimate until measured with real providers
- [ ] T020 With real providers, take one interview, recompute, and compare the report's usage with the vendors' usage dashboards; record differences in `docs/m4-results.md`

## Dependencies & Execution Order

- T001 → T002 → T008. T003 → T009.
- Tests (T004-T007) before their implementation; T005 and T006 need T003.
- T008 → T009 → T010 → T011 → T012. T013 → T014 → T015.
- T017-T019 after the story. T020 needs Deepgram and Anthropic keys and does not block the rest.

## Parallel Opportunities

- Tests T004-T007 together.
- The page (T013-T015) can be built against the contract while the backend (T008-T012) is written.

## Implementation Strategy

One user story: price calculation, then the report endpoint, then the page. Everything except
T020 can be done with stand-ins; costs are then structurally correct but not real until a real
interview is measured.

## Implementation Notes (2026-12-07)

- Open: T020 (needs Deepgram and Anthropic keys).
- Beyond the list: interviewer lines are now stored when speech starts, so one cut off by the end of
  a session is kept (`backend/app/agents/interview.py`).
- T015: the "View report" link is visible to the candidate, per the open-access decision.

## Phase 5: Analysis Remediation (2026-12-07)

- [X] T021 [US1] Record the turn ID on text-to-speech usage and link all speech-to-text usage since the previous turn, in `backend/app/agents/interview.py`, `backend/app/agents/transcription.py` and `backend/app/telemetry/usage.py` (data-model.md `ProviderUsage.turn_id`, `ProviderUsage.latency_ms`)
- [X] T022 [US1] Record one usage row per failed speech attempt, retries included, in `backend/app/agents/transcription.py` (data-model.md `ProviderUsage.attempt`)
- [X] T023 Update the report body contract in `specs/000-overview/contracts/api.md`, the usage rules in `specs/000-overview/data-model.md` and SC-008 in `spec.md`
