# Quickstart: Validate the Report

| Check | Do | Expect |
|---|---|---|
| Complete | Fetch after a full interview | Every item in FR-022 |
| Partial | Fetch after early end and after failure | Available data, final state, not-asked questions |
| In progress | Fetch during an interview | 409 |
| Reconcile | Compare rows with totals and provider calls in logs | All calls counted (SC-008) |
| Missing price | Remove a price | Cost unknown, `cost_complete=false` |
| Page | Open the report page | STT, LLM, TTS shown separately with total |
