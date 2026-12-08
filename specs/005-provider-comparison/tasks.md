# Tasks: Compare Providers and Judge Feasibility

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/cli.md](contracts/cli.md), [quickstart.md](quickstart.md); shared [research](../000-overview/research.md) sections 3-5

**Requires**: features 003 and 004 (built; their real-provider checks are still open).

**Tests**: Included, as the constitution requires. They use stand-ins or mocks and need no key.

**Needs from people**: a speaker who agrees to be recorded (T019), provider keys (T025, T027), a competency lead's questions and labels (T026).

**Open outside this list**: constitution Principle III asks for a session ID and turn ID on every provider call, which offline comparison runs do not have. Change it with `/speckit-constitution`.

**Where details are narrowed**: the notes below fill gaps in the design documents.

- Test data lives under `backend/tests/`, not the repository-root `tests/` shown in plan.md.
- `Labelled answer.question_id` is the 1-based position of the question in `backend/app/config/profiles/senior_java.yaml`.
- `--models` takes model IDs for `--kind llm` and `provider:model` pairs for `stt` and `tts`.
- The runner calls adapters directly, without retries and without writing to the database; the CSV is the usage record.
- **Interview keys**: the configured provider uses `STT_API_KEY` or `TTS_API_KEY`, as now.
- **Comparison keys**: a vendor uses its own key (`DEEPGRAM_API_KEY`, `ASSEMBLYAI_API_KEY`, `CARTESIA_API_KEY`) if set, else the capability key when it is the configured provider, else the run exits with code 2.
- **Voices**: `TTS_VOICE` applies to Deepgram only. Cartesia uses `CARTESIA_MODEL` and `CARTESIA_VOICE`, for interviews and comparisons; `cartesia:<model>` in `--models` overrides the model.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 [P] Ignore recordings and generated audio (`backend/tests/audio/*.wav`, `docs/comparison-results/**/*.wav`) in `.gitignore`; voice recordings are not committed
- [ ] T002 [P] Check current LiveKit Agents documentation for the AssemblyAI STT and Cartesia TTS plugins (constructor arguments, model and voice IDs, key terms, usage metrics, main-thread registration) and the vendors' public prices; record them, with URLs and date, in `specs/005-provider-comparison/research.md`. Omit a price that cannot be confirmed

## Phase 2: Foundational (blocks the speech work)

- [ ] T003 Add optional `deepgram_api_key`, `assemblyai_api_key`, `cartesia_api_key` (`SecretStr`), `cartesia_model` and `cartesia_voice` to `backend/app/config/settings.py` and `.env.example`, following the key and voice notes above

**Checkpoint**: earlier tests pass.

## Phase 3: User Story 1 - Compare providers and judge feasibility (MVP)

**Goal**: a reviewer changes provider or model settings, repeats the same inputs, and compares accuracy, latency, assessment quality and cost.

**Independent Test**: [quickstart.md](quickstart.md), running the same saved answers through two model tiers.

### LLM comparison (done; real run 2026-12-08 in `docs/comparison-results/`)

- [X] T004 [P] [US1] Tests in `backend/tests/unit/test_compare.py`, with stand-in LLMs: answer file validation; without `--yes` no calls are made; each model gets identical `EvaluationInput`; a failed or invalid reply becomes a row and the run continues; agreement, consistency, failure rate, p50/p90 latency and cost in the summary; unknown price shown as unknown; exit code 2 for bad configuration
- [X] T005 [P] [US1] Write at least 20 synthetic answers, 5 per category, in `backend/tests/data/answers.yaml`, per data-model.md `Labelled answer.id`, `Labelled answer.question_id`, `Labelled answer.answer_text`, `Labelled answer.category`, `Labelled answer.expected_assessment`, `Labelled answer.labelled_by`; set `labelled_by: unvalidated` until a competency lead confirms the labels
- [X] T006 [US1] Implement `--kind llm` in `backend/app/evaluation/compare.py` per [contracts/cli.md](contracts/cli.md), using `create_llm`, `schema.check` and `telemetry.pricing.cost`, concurrency 1; the pre-run estimate assumes 1,200 input and 500 output tokens per call
- [X] T007 [US1] In `backend/app/evaluation/compare.py`, write the CSV and a side-by-side Markdown summary to `--out`, per data-model.md `Result row.run_id`, `Result row.provider`, `Result row.model`, `Result row.input_id`, `Result row.repeat`, `Result row.output assessment`, `Result row.agrees`, `Result row.latency_ms`, `Result row.units`, `Result row.cost_usd`, `Result row.outcome`; add a `requested_model` column, group by it, and update `specs/005-provider-comparison/data-model.md`; state in the summary when any label is `unvalidated`

### Alternative speech providers

- [ ] T008 [P] [US1] Tests in `backend/tests/unit/test_provider_selection.py`: each configured provider builds its adapter with the capability key; unknown provider or missing key fails at startup naming the setting, without printing a key
- [ ] T009 [US1] Add the AssemblyAI adapter in `backend/app/ai/stt/assemblyai.py`; select it in `backend/app/ai/stt/__init__.py` and `backend/app/config/settings.py` (`stt_provider`, key and stand-in value checks); import the plugin on the main thread in `backend/app/agents/worker.py`, as is done for Deepgram; add the plugin to `backend/pyproject.toml`
- [ ] T010 [US1] Add the Cartesia adapter in `backend/app/ai/tts/cartesia.py`; select it in `backend/app/ai/tts/__init__.py` and `backend/app/config/settings.py` (`tts_provider`, key, voice and stand-in value checks); import the plugin on the main thread in `backend/app/agents/worker.py`; add the plugin to `backend/pyproject.toml`
- [ ] T011 [US1] Add AssemblyAI and Cartesia prices from T002 to `backend/app/config/pricing.yaml`
- [ ] T012 [US1] Confirm interview behaviour does not depend on a vendor name outside `backend/app/ai/` and `backend/app/config/`; fix any that does in `backend/app/agents/` (plugin imports and price notes in the report may name vendors) (spec acceptance scenario 1)
- [ ] T013 [P] [US1] Test in `backend/tests/unit/test_interview_loop.py`: the same scripted interview with a second stand-in LLM adapter gives the same question sequence and end state, with the provider name recorded in usage (spec acceptance scenario 1)

**Checkpoint**: T008 and T013 pass; each new provider starts the agent worker.

### Speech comparison

- [ ] T014 [US1] Before the code, describe speech runs in `specs/005-provider-comparison/contracts/cli.md` (`provider:model`, `--answers`, relative `--out` starting at the repository root, exit codes) and `specs/005-provider-comparison/data-model.md` (what each result column means for STT and TTS, `ratings.csv`, and the allowed values of `category`, `expected_assessment` and `labelled_by`, including `unvalidated`)
- [ ] T015 [P] [US1] Tests in `backend/tests/unit/test_compare_speech.py`, with stand-ins: same input for each provider, key rule, term score, time to first audio, cost, failure rows, dry run
- [ ] T016 [US1] Implement `--kind stt` in `backend/app/evaluation/compare.py`: stream each `backend/tests/audio/*.wav` at real-time speed through each adapter and score terms with `accuracy.script_terms` and `accuracy.score`; the score goes in `Result row.output assessment`; exit 2 with a clear message when there is no audio
- [ ] T017 [US1] Implement `--kind tts` in `backend/app/evaluation/compare.py`: synthesize the lines of `backend/tests/audio/script.md` with each adapter, measure time to first audio, save the audio and a `ratings.csv` with an empty 1-5 column to `--out`

**Checkpoint**: T015 passes; stand-in speech runs produce results.

### Feasibility report

- [X] T018 [US1] Draft `docs/feasibility.md` with every FR-030 topic and the 10-minute cost with pricing assumptions (SC-009), drawn from `docs/m1-results.md` to `docs/m4-results.md` and `docs/comparison-results/`; use the measured tokens per evaluation instead of the 500 output tokens assumed in M4; mark each figure as measured, estimated or not measured, and say the agreement labels are unvalidated

## Phase 4: Polish

- [ ] T019 [P] With the speaker's agreement to the audio being sent to the speech vendors, record the three runs in `backend/tests/audio/script.md` (clear, paused, noisy) as WAV files in `backend/tests/audio/`, reading only the script (needs a person)
- [ ] T020 [P] Update `README.md`: run a comparison, add recordings, switch providers
- [ ] T021 Run the stand-in rows of [quickstart.md](quickstart.md) (swap provider, bad config, dry run, fairness) and record them in `docs/m5-results.md`
- [ ] T022 [P] Write instructions for the listener who fills in `ratings.csv` in `docs/comparison-results/README.md`
- [ ] T023 [P] Refresh stale text: `backend/` test paths in `specs/005-provider-comparison/plan.md` and `data-model.md`, the vendor assumption in `spec.md`, and the "invalid-output rate" metric in `research.md` (reported together with failed calls)
- [ ] T024 Run `uv run pytest` and `uv run ruff check` in `backend/`; fix failures
- [ ] T025 With Deepgram, AssemblyAI and Cartesia keys, run the STT and TTS comparisons into `docs/comparison-results/` and have a person rate the voices
- [ ] T026 With a competency lead's questions and labels, rerun `--kind llm` and record agreement against the 80% target (SC-006) in `docs/comparison-results/`
- [ ] T027 Run full interviews per configuration, check them with `app.evaluation.run_check`, and replace the estimates in `docs/feasibility.md` with measurements

## Dependencies & Execution Order

- T002 → T009, T010, T011. T003 → T008 → T009 → T010 → T012 (shared `settings.py`, `worker.py` and `pyproject.toml`).
- T014 → T015 → T016 → T017 (one file, `compare.py`). T009 → T016. T010 → T017.
- T018 can start now; T027 finishes it.
- T019, T010, T009, T017 → T025. T026 needs only the lead's input. T025 → T027.
- T024 after the code tasks.

## Parallel Opportunities

- T002 and T003.
- T013, T018, T020, T022 and T023 alongside the speech work.
- The listening instructions and the recordings (T022, T019) need no code.

## Implementation Strategy

**MVP (done)**: the model comparison, T001 and T004-T007.

**Next**: T018, which needs no new keys and produces the deliverable the POC is judged on.
Then the speech providers (T002, T003, T008-T013) and speech comparison (T014-T017). If
AssemblyAI and Cartesia keys will not be available, skip those and record in the report that
speech vendors were not compared.
