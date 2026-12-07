# Data Model: Comparison

No database tables. Files only.

- **Labelled answer** (`tests/data/answers.yaml`): id, question_id, answer_text, category, expected_assessment, labelled_by (role, not a name).
- **Result row** (CSV): run_id, provider, model, input_id, repeat, output assessment, agrees, latency_ms, units, cost_usd, outcome.
