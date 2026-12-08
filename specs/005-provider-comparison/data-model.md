# Data Model: Comparison

No database tables. Files only.

- **Labelled answer** (`tests/data/answers.yaml`): id, question_id, answer_text, category, expected_assessment, labelled_by (role, not a name).
- **Result row** (CSV): run_id, provider, requested_model, model (the one that answered), input_id, repeat, output assessment (column `output_assessment`), agrees, latency_ms, units, cost_usd (empty when unknown), outcome (OK, ERROR, TIMEOUT, REFUSED, or INVALID when the output fails the concept checks).
