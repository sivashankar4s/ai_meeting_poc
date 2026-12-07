# Implementation Plan: Interview Report with Usage and Cost

**Branch**: `004-interview-report-cost` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

A report service assembles stored session, turns, evaluations and usage into one response, with costs from a configured price list, and a simple report page. This is milestone M4.

**Requires first**: 001 to 003 implemented, including usage rows from each provider.

## Technical Context

**Language/Version**: Python 3.13; TypeScript 5.x on Node 22
**Primary Dependencies**: as [shared plan](../000-overview/plan.md), plus no new libraries
**Storage**: PostgreSQL 16
**Testing**: pytest with fake providers; Vitest; [quickstart.md](quickstart.md)
**Target Platform**: local Windows machine; desktop browser
**Project Type**: web application plus agent worker
**Performance Goals**: report returned in a few seconds
**Constraints**: localhost only; secrets on the backend
**Scale/Scope**: one session at a time

## Constitution Check

| Principle | This feature | Pre | Post |
|---|---|---|---|
| I Deterministic control | Read only | n/a | n/a |
| II Swappable providers | Prices keyed by provider and model | Pass | Pass |
| III Measure everything | Totals all usage; flags gaps | Pass | Pass |
| IV Fair assessment | States it is not a hiring decision | Pass | Pass |
| V Privacy and secrets | No auth: localhost and test data only | Pass | Pass |
| VI Layer by layer | Testable from seeded data | Pass | Pass |

## Project Structure

Documents in this folder: `research.md`, `data-model.md`, `contracts/`, `quickstart.md`.

```text
backend/app/
├── telemetry/pricing.py
├── config/pricing.yaml
├── api/report.py
└── sessions/report.py
frontend/src/pages/ReportPage.tsx
```

**Structure Decision**: extends the [shared structure](../000-overview/plan.md).

## Order of work

1. Price list and cost calculation.
2. Report service and endpoint.
3. Report page.
4. Reconcile one real session.

## Risks

- Speech prices must be entered from vendor pages.
- Estimates differ from invoices (rounding, free tiers, minimums).

## Complexity Tracking

No violations.
