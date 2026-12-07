# Research: Comparison

## 1. LLM comparison
- Decision: at least 20 labelled answers (5 per category: correct, partial, incorrect, incomplete), each run 3 times per model to see consistency.
- Models: `claude-opus-5-5` and `claude-haiku-5-5`, same prompt and input.
- Metrics: agreement with label, consistency across runs, invalid-output rate, p50 and p90 latency, tokens, cost.

## 2. Speech comparison
- Decision: same recorded audio through each STT; word accuracy on technical terms. Same sentences through each TTS; time to first audio, cost, and listener rating 1-5.
- Alternatives to choose when keys are available: AssemblyAI (STT), Cartesia (TTS). Plugin APIs not yet checked.

## 3. Runner
- Decision: a Python command writing CSV and Markdown; no dashboard.
- Concurrency 1 so latencies are not distorted.
