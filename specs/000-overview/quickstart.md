# Quickstart: Validating the POC

Commands describe the intended layout; they work once the tasks are implemented.

## Prerequisites
Docker Desktop running, Python 3.13 with `uv`, Node 22, a microphone, API keys for Deepgram and Anthropic.

**Decision (2026-12-04): Docker is not used for now.** All services run natively; use `scripts/start.ps1` and the root README. The Docker lines below are not current.

## Setup
```powershell
Copy-Item .env.example .env          # fill keys; LiveKit dev values are in the example
docker compose up -d                 # LiveKit and PostgreSQL
cd backend; uv sync; uv run alembic upgrade head; uv run python -m app.seed
uv run uvicorn app.asgi:app --host 127.0.0.1 --port 8000
uv run python -m app.agents.worker start     # second terminal, in backend
cd ../frontend; npm install; npm run dev   # third terminal
```

## Validation by story

| Story | Do | Expect |
|---|---|---|
| 1 Join | Create a session in the UI, join, allow the mic; repeat with mic denied; drop the network briefly | Both sides audible; error with retry; reconnect banner |
| 2 Transcript | Read the scripted sentences, clear and noisy | Interim and final text; ordered turns stored |
| 3 Interview | Run the sample profile; give strong, partial, wrong and no answers; end one early; run one with 1-minute duration | At most one follow-up each; correct final states and end reasons |
| 4 Report | `GET /api/v1/sessions/{id}/report` | Matches `contracts/api.md`; costs split by capability |
| 5 Compare | `uv run python -m app.evaluation.compare --models claude-opus-5-5,claude-haiku-5-5` | Table of assessment agreement, latency, tokens, cost |
| 6 Recording | Run disabled, consented, declined | Audio stored only when consented |

## Tests
```powershell
cd backend; uv run pytest        # uses fake providers
cd ../frontend; npm test
```
