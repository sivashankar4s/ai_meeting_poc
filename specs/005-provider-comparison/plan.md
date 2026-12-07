# Implementation Plan: Compare Providers and Judge Feasibility

**Branch**: `005-provider-comparison` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

Repeatable command-line comparisons run the same sample answers through model tiers and the same audio and text through speech providers, producing tables of quality, latency and cost, and a feasibility report. This is milestone M5.

**Requires first**: 003 and 004 implemented; a labelled answer set and recorded test audio.

## Technical Context

**Language/Version**: Python 3.13; TypeScript 5.x on Node 22
**Primary Dependencies**: as [shared plan](../000-overview/plan.md), plus optional second STT and TTS plugins
**Storage**: PostgreSQL 16
**Testing**: pytest with fake providers; Vitest; [quickstart.md](quickstart.md)
**Target Platform**: local Windows machine; desktop browser
**Project Type**: web application plus agent worker
**Performance Goals**: comparison is reproducible from fixed inputs
**Constraints**: localhost only; secrets on the backend
**Scale/Scope**: one session at a time

## Constitution Check

| Principle | This feature | Pre | Post |
|---|---|---|---|
| I Deterministic control | Offline runs | n/a | n/a |
| II Swappable providers | Switch by configuration; add one alternative each for STT and TTS | Pass | Pass |
| III Measure everything | Every run records usage and latency | Pass | Pass |
| IV Fair assessment | Agreement judged against a human label | Pass | Pass |
| V Privacy and secrets | Synthetic data only | Pass | Pass |
| VI Layer by layer | Each layer compared on its own | Pass | Pass |

## Project Structure

Documents in this folder: `research.md`, `data-model.md`, `contracts/`, `quickstart.md`.

```text
backend/app/evaluation/compare.py
backend/app/ai/{stt,tts}/<alternative>.py
tests/data/answers.yaml, audio/
docs/{comparison-results/,feasibility.md}
```

**Structure Decision**: extends the [shared structure](../000-overview/plan.md).

## Order of work

1. Labelled answer set.
2. LLM comparison command.
3. Alternative speech adapters and comparisons.
4. Full-interview runs per configuration.
5. Feasibility report.

## Risks

- Labels need a competency lead; without them SC-006 cannot be judged.
- Alternative speech vendors need extra keys.
- Each run costs money.

## Complexity Tracking

No violations.
