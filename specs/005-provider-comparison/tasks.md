# Tasks: Compare Providers and Judge Feasibility

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/cli.md](contracts/cli.md), [quickstart.md](quickstart.md); shared [research](../000-overview/research.md) sections 3-5

**Requires**: features 003 and 004 (built; their real-provider checks are still open).

**Tests**: Included, as the constitution requires. They use stand-ins or mocks and need no key.

**Needs from people**: a competency lead's questions and labels (T005, T023), voice recordings (T017), provider keys (T022, T023, T024).

**Where details are narrowed**: the notes below fill gaps in the design documents.

- Test data lives under `backend/tests/`, not the repository-root `tests/` shown in plan.md.
- `Labelled answer.question_id` is the 1-based position of the question in `backend/app/config/profiles/senior_java.yaml`.
- `--models` takes model IDs for `--kind llm` and `provider:model` pairs for `stt` and `tts`.
- The runner calls adapters directly, without retries and without writing to the database; the CSV is the usage record, as there is no session or turn.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 [P] Ignore recordings and generated audio (`backend/tests/audio/*.wav`, `docs/comparison-results/**/*.wav`) in `.gitignore`; voice recordings are not committed
- [ ] T002 [P] Check current LiveKit Agents documentation for the AssemblyAI STT and Cartesia TTS plugins (constructor arguments, key terms, usage metrics) and the vendors' public prices; record both, with URLs and date, in `specs/005-provider-comparison/research.md`. Omit a price that cannot be confirmed

## Phase 2: Foundational (blocks the story)

- [ ] T003 Add optional `assemblyai_api_key` and `cartesia_api_key` (`SecretStr`) to `backend/app/config/settings.py` and `.env.example`, so one comparison run can hold keys for two vendors of the same capability

**Checkpoint**: earlier tests pass.

## Phase 3: User Story 1 - Compare providers and judge feasibility (MVP)

**Goal**: a reviewer changes provider or model settings, repeats the same inputs, and compares accuracy, latency, assessment quality and cost.

**Independent Test**: [quickstart.md](quickstart.md), running the same saved answers through two model tiers.

### LLM comparison

- [X] T004 [P] [US1] Tests in `backend/tests/unit/test_compare.py`, with stand-in LLMs: answer file validation; without `--yes` no calls are made; each model gets identical `EvaluationInput`; a failed or invalid reply becomes a row and the run continues; agreement, consistency, invalid rate, p50/p90 latency and cost in the summary; unknown price shown as unknown; exit code 2 for bad configuration
- [X] T005 [P] [US1] Write at least 20 synthetic answers, 5 per category, in `backend/tests/data/answers.yaml`, per data-model.md `Labelled answer.id`, `Labelled answer.question_id`, `Labelled answer.answer_text`, `Labelled answer.category`, `Labelled answer.expected_assessment`, `Labelled answer.labelled_by`; set `labelled_by: unvalidated` until a competency lead confirms the labels
- [X] T006 [US1] Implement `--kind llm` in `backend/app/evaluation/compare.py` per [contracts/cli.md](contracts/cli.md), using `create_llm`, `schema.check` and `telemetry.pricing.cost`, concurrency 1; the pre-run estimate assumes 1,200 input and 500 output tokens per call
- [X] T007 [US1] In `backend/app/evaluation/compare.py`, write the CSV and a side-by-side Markdown summary to `--out`, per data-model.md `Result row.run_id`, `Result row.provider`, `Result row.model`, `Result row.input_id`, `Result row.repeat`, `Result row.output assessment`, `Result row.agrees`, `Result row.latency_ms`, `Result row.units`, `Result row.cost_usd`, `Result row.outcome`; add a `requested_model` column (a refusal fallback can answer with another model), group by it, and update `specs/005-provider-comparison/data-model.md`; state in the summary when any label is `unvalidated`

**Checkpoint**: T004 passes; a stand-in run produces the CSV and summary.

### Alternative speech providers

- [ ] T008 [P] [US1] Tests in `backend/tests/unit/test_provider_selection.py`: each configured provider builds its adapter; unknown provider or missing key fails at startup naming the setting, without printing a key
- [ ] T009 [US1] Add the AssemblyAI adapter in `backend/app/ai/stt/assemblyai.py`, select it in `backend/app/ai/stt/__init__.py` and `backend/app/config/settings.py` (`stt_provider`, key and stand-in value checks), and add the plugin to `backend/pyproject.toml`
- [ ] T010 [US1] Add the Cartesia adapter in `backend/app/ai/tts/cartesia.py`, select it in `backend/app/ai/tts/__init__.py` and `backend/app/config/settings.py` (`tts_provider`, key and stand-in value checks), and add the plugin to `backend/pyproject.toml`
- [ ] T011 [US1] Add AssemblyAI and Cartesia prices from T002 to `backend/app/config/pricing.yaml`
- [ ] T012 [US1] Confirm no interview code outside `backend/app/ai/` and `backend/app/config/` depends on a vendor name; fix any that does in `backend/app/agents/` or `backend/app/sessions/report.py` (spec acceptance scenario 1)

### Speech comparison

- [ ] T013 [P] [US1] Tests in `backend/tests/unit/test_compare_speech.py`, with stand-ins: same input for each provider, term score, time to first audio, cost, failure rows, dry run
- [ ] T014 [US1] Implement `--kind stt` in `backend/app/evaluation/compare.py`: stream each `backend/tests/audio/*.wav` at real-time speed through each adapter and score terms with `accuracy.script_terms` and `accuracy.score`; the score goes in `Result row.output assessment`; exit 2 with a clear message when there is no audio
- [ ] T015 [US1] Implement `--kind tts` in `backend/app/evaluation/compare.py`: synthesize the lines of `backend/tests/audio/script.md` with each adapter, measure time to first audio, save the audio and a `ratings.csv` with an empty 1-5 column to `--out`

**Checkpoint**: T008 and T013 pass.

### Feasibility report

- [ ] T016 [US1] Draft `docs/feasibility.md` with every FR-030 topic and the 10-minute cost with pricing assumptions, drawn from `docs/m1-results.md` to `docs/m4-results.md`; mark each figure as measured, estimated or not measured

## Phase 4: Polish

- [ ] T017 [P] Record the three runs described in `backend/tests/audio/script.md` (clear, paused, noisy) as WAV files in `backend/tests/audio/` (needs a person)
- [ ] T018 [P] Update `README.md`: run a comparison, add recordings, switch providers
- [ ] T019 Run the stand-in rows of [quickstart.md](quickstart.md) (swap provider, bad config, dry run, fairness) and record them in `docs/m5-results.md`
- [ ] T020 [P] Add a rating column and instructions for the listener in `docs/comparison-results/README.md`
- [ ] T021 Run `uv run pytest` and `uv run ruff check` in `backend/`; fix failures
- [ ] T022 With Anthropic, Deepgram, AssemblyAI and Cartesia keys, run the three comparisons into `docs/comparison-results/` and have a person rate the voices (SC-009)
- [ ] T023 With a competency lead's questions and labels, rerun `--kind llm` and record agreement against the 80% target (SC-006) in `docs/comparison-results/`
- [ ] T024 Run full interviews per configuration, check them with `app.evaluation.run_check`, and replace the estimates in `docs/feasibility.md` with measurements

## Dependencies & Execution Order

- T002 → T009, T010, T011. T003 → T014, T015.
- Tests before their implementation: T004 → T006; T008 → T009; T013 → T014.
- T005 → T006 → T007 → T014 → T015 (one file, `compare.py`).
- T009 → T010 (shared `settings.py` and `pyproject.toml`) → T012.
- T017 → T022. T022 → T023, T024. T016 can be drafted any time and is finished by T024.

## Parallel Opportunities

- T001 and T002.
- T004 and T005; T008 and T013.
- Speech adapters (T008-T012) alongside the LLM comparison (T004-T007).

## Implementation Strategy

**MVP**: T001, T004-T007. This compares the two model tiers (SC-009) and needs only an Anthropic key to produce real numbers. It does not depend on the second speech vendors.

Next, the speech adapters and comparisons, then the report draft. Everything up to T021 except
T017 can be done with stand-ins; T022-T024 turn the draft into a feasibility decision.
