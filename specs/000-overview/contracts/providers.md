# Provider Adapter Contract

Selected by `STT_PROVIDER`, `LLM_PROVIDER`, `TTS_PROVIDER` plus `*_MODEL`, `*_API_KEY`, `TTS_VOICE`.

- STT: returns a LiveKit-compatible streaming STT component.
- TTS: returns a LiveKit-compatible TTS component.
- LLM: `evaluate(input) -> (EvaluationResult, Usage)`, independent of LiveKit.
- Every adapter reports provider, model, usage units, latency and outcome to the usage recorder.
- Each capability has a `fake` provider for tests (no network, no cost).
- An unknown provider or missing key fails at startup with a clear message.
