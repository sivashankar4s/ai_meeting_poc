# Contract: Comparison Command

`uv run python -m app.evaluation.compare --kind llm|stt|tts --models a,b --repeat 3 --out docs/comparison-results/`

Prints the number of calls and an estimated cost and requires `--yes` to proceed. A failed call is a result row, not a crash. Exit code 0 when the run finishes, 2 for bad configuration.
