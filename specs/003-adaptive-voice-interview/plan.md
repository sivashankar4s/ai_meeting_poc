# Implementation Plan: Adaptive Voice Interview

**Branch**: `003-adaptive-voice-interview` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

An application-owned interview loop speaks each question, collects the answer, evaluates it with Claude using structured output, applies the next-step rules and ends the session. Built in two steps: the evaluator on saved text first, then voice. This is milestone M3.

**Requires first**: 001 and 002 implemented; 5 real questions with expected concepts.

## Technical Context

**Language/Version**: Python 3.13; TypeScript 5.x on Node 22
**Primary Dependencies**: as [shared plan](../000-overview/plan.md), plus anthropic, Deepgram TTS
**Storage**: PostgreSQL 16
**Testing**: pytest with fake providers; Vitest; [quickstart.md](quickstart.md)
**Target Platform**: local Windows machine; desktop browser
**Project Type**: web application plus agent worker
**Performance Goals**: spoken response within 5 s in at least 90% of turns (SC-005)
**Constraints**: localhost only; secrets on the backend
**Scale/Scope**: one session at a time

## Constitution Check

| Principle | This feature | Pre | Post |
|---|---|---|---|
| I Deterministic control | State machine decides; LLM proposes | Pass | Pass |
| II Swappable providers | LLM and TTS adapters plus fakes | Pass | Pass |
| III Measure everything | Usage and turn latency recorded | Pass | Pass |
| IV Fair assessment | No score on unclear or failed evaluation | Pass | Pass |
| V Privacy and secrets | Only question, rubric and answer sent | Pass | Pass |
| VI Layer by layer | Evaluator tested before voice | Pass | Pass |

## Project Structure

Documents in this folder: `research.md`, `data-model.md`, `contracts/`, `quickstart.md`.

```text
backend/app/
├── ai/llm/            # factory, anthropic, fake
├── ai/tts/            # factory, deepgram, fake
├── evaluation/        # prompt, schema, validation
├── sessions/          # interview state machine, next-step rules, timer
├── agents/interview.py
├── api/evaluations.py
└── persistence/       # AnswerEvaluation, QuestionProgress, TurnLatency
frontend/src/components/InterviewRoom/QuestionView
```

**Structure Decision**: extends the [shared structure](../000-overview/plan.md).

## Order of work

1. State machine and next-step rules, fully unit tested.
2. Evaluation schema, prompt, Claude adapter, evaluations endpoint; try on saved answers.
3. TTS adapter and speaking questions.
4. Interview loop, timer, end paths, failures.
5. UI and quickstart.

## Risks

- The 5 s target may be missed with the default model.
- Placeholder questions cannot validate assessment quality.
- Server-side refusal fallback combined with parsed output is unconfirmed.
- Needs Anthropic and Deepgram keys.

## Complexity Tracking

No violations.
