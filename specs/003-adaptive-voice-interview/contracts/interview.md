# Contract: Interview

- Evaluation input and output: [evaluation schema](../../000-overview/contracts/evaluation-schema.md).
- Events and `retry_speech`: [room contract](../../000-overview/contracts/room-events.md).
- Endpoints: `start`, `evaluations`, `end` in the [API](../../000-overview/contracts/api.md).
- The agent starts the interview automatically once JOINED; `start` exists for testing.
- `end` with `agent_unavailable` is refused once IN_PROGRESS.
- LLM: 8 s timeout, one retry for timeout or invalid output, then NOT_ASSESSED.
- TTS: at most 2 retries, then text only.
