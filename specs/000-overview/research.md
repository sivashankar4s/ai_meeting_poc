# Research and Decisions

Package versions were read from PyPI and npm on 2026-12-04. Library APIs (LiveKit Agents,
Deepgram plugin) were not verified against documentation; the first task of each milestone
must confirm them. STT/TTS vendor choices are proposals and have not been benchmarked.

## 1. LiveKit hosting
- Decision: self-hosted LiveKit server in Docker Compose (dev mode) on the developer machine.
- Rationale: no account needed; matches the non-public environment required by FR-023.
- Alternative: LiveKit Cloud (less setup, more realistic network latency). Switching changes only `LIVEKIT_*` settings.
- Risk: WebRTC UDP through Docker Desktop on Windows; confirm in M1, fall back to the native server binary or Cloud.

**Update 2026-12-04**: Docker is not used for now. LiveKit runs as the native Windows server and PostgreSQL as a project-local instance on port 5433.

## 2. Agent conversation control
- Decision: LiveKit Agents `AgentSession` provides VAD, turn detection, STT and TTS. Its automatic LLM reply is NOT used: when a user turn completes, our code calls the evaluator, the state machine picks the next step, and the agent speaks that text.
- Rationale: constitution I (deterministic control) and fewer LLM calls (FR-029).
- Alternative: LLM-driven agent with tools; rejected because the model would control flow.
- Dispatch: explicit agent dispatch tied to the join token's room.

## 3. Speech-to-text
- Decision: Deepgram streaming as first adapter.
- Rationale: streaming with interim results, vocabulary hints for technical terms, LiveKit plugin.
- Alternatives to compare in M5: AssemblyAI, OpenAI, local Whisper (post-turn, no per-minute fee).

## 4. Text-to-speech
- Decision: Deepgram TTS as first adapter (one vendor key for both speech services).
- Alternatives to compare in M5: Cartesia, ElevenLabs, OpenAI.

## 5. LLM
- Decision: Anthropic Claude through the official `anthropic` Python SDK. Default `claude-opus-5-5` (advanced tier), compared with `claude-haiku-5-5` (cost-effective tier).
- Structured output: `client.messages.parse(..., output_format=PydanticModel)`; read `parsed_output`.
- Settings: set effort explicitly (`output_config.effort`, start `low` for latency), bounded `max_tokens` with headroom for thinking (start 2000), no sampling parameters, check `stop_reason` before reading content.
- Retries: SDK `max_retries=0`, one retry in our code (spec: retry once), 8 s timeout.
- Prices per 1M tokens (input/output), cached reference dated 2026-11-03: Opus 5.5 $4/$20; Haiku 5.5 $0.10/$0.50 (prompts up to 100K). Re-check before reporting.
- Rough LLM estimate (assumed 10 calls, 1.2k input, 500 output tokens each): about $0.15 Opus, $0.004 Haiku. To be replaced by measurements.
- Refusal fallback: enable server-side fallback for Opus 5.5; confirm how it combines with `parse` during M3. Record the model that actually answered.
- The adapter interface allows other vendors later.

## 6. Unclear and empty answers
- Decision: three checks: empty text; STT confidence below a configured threshold; evaluator returns `UNCLEAR`. All lead to "please repeat" (max 2), then `NOT_ASSESSED` with no penalty. Silence after the question uses a timeout and ends as `NOT_DEMONSTRATED`.

Update 2026-12-04: the LiveKit docs checked show no confidence value on transcript events; the confidence check applies only if the SDK exposes one (see 002 research).

## 7. Persistence and agent-to-backend access
- Decision: PostgreSQL 16, SQLAlchemy 2 (async), Alembic. The agent worker imports the same service layer as the API and writes directly (allowed by requirement section 9). State changes use a conditional update on the current state so API and agent cannot overwrite each other.
- Alternative: agent calls HTTP endpoints; adds latency and failure points. The endpoints still exist for testing and offline evaluation.

## 8. Live UI updates
- Decision: LiveKit transcription streams for interim/final text; a data topic `interview.events` for state and question events. No separate websocket.

## 9. Recording
- Decision: when enabled and consented, the agent writes the candidate audio track to a file and uploads it to an S3-compatible endpoint.
- Alternative: LiveKit Egress; rejected because it needs extra services. S3 test server to be picked when story 6 starts.

## 10. Cost calculation
- Decision: `backend/app/config/pricing.yaml` holds unit prices with source and date; cost is computed per call and stored. STT/TTS prices are filled from vendor pages, never defaulted to zero: a missing price yields "unknown".

## 11. Latency measurement
- Decision: record per call, plus per turn from end of candidate speech to first interviewer audio (SC-005 target 5 s).

## 12. Versions and tooling
- Python 3.13 (installed; confirm plugin wheels in M1, else 3.12 via `uv`), `uv`, livekit-agents 1.9, livekit-api 2.0, FastAPI 0.165, SQLAlchemy 2.1, Pydantic 2.14.
- Node 22, React 19, Vite 8, livekit-client 2.x, @livekit/components-react 2.x, TypeScript 5.x (7.0 is current but very new; avoided to limit tooling risk).
- Tests: pytest, pytest-asyncio; Vitest. Fake STT/LLM/TTS adapters let the flow run without keys or cost.
- Docker Desktop is installed but was not running when checked.
