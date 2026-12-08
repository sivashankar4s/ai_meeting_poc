# AI Mock Interview POC

Specs are in `specs/` (start at `specs/000-overview/spec.md`). Implemented so far: joining a live
interview room (001), speech transcription (002), the adaptive voice interview (003), the report
with cost (004) and video with an animated interviewer (007). Provider comparison (005) is partly
built: the model comparison only.

> **Do not expose this application publicly or use real candidate data.** It has no authentication.

## Run (Windows, no Docker)

Prerequisites: Python 3.13 with `uv`, Node 22, PostgreSQL 16, and a desktop browser with a camera and
microphone.

Local services live in `.local/` (not committed). On a new machine, download
`livekit-server` for Windows from https://github.com/livekit/livekit/releases into
`.local/livekit/`, and create a project database cluster:

```powershell
& "C:\Program Files\PostgreSQL\16\bin\initdb.exe" -D .local\pgdata -U interview -A scram-sha-256 -W -E UTF8
# when asked, use the password from DATABASE_URL in .env.example
& "C:\Program Files\PostgreSQL\16\bin\pg_ctl.exe" -D .local\pgdata -o "-p 5433 -c listen_addresses=127.0.0.1" -l .local\pg.log start
& "C:\Program Files\PostgreSQL\16\bin\createdb.exe" -h 127.0.0.1 -p 5433 -U interview interview
& "C:\Program Files\PostgreSQL\16\bin\createdb.exe" -h 127.0.0.1 -p 5433 -U interview interview_test
```

First time:

```powershell
Copy-Item .env.example .env
cd backend; uv sync; uv run alembic upgrade head; uv run python -m app.seed; cd ..
cd frontend; npm install; cd ..
```

Each time:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
powershell -ExecutionPolicy Bypass -File scripts\stop.ps1    # when finished
```

Logs are in `.local\logs\`. To run by hand instead, start PostgreSQL with the `pg_ctl ... start` line above, then one terminal per command:

```powershell
.\.local\livekit\livekit-server.exe --dev --bind 127.0.0.1
cd backend; uv run uvicorn app.asgi:app --host 127.0.0.1 --port 8000
cd backend; uv run python -m app.agents.worker start
cd frontend; npm run dev
```

Open http://127.0.0.1:5173.

Docker is not used. `docker-compose.yml` is kept, untested, for possible later use.

## Camera and animated interviewer

**A camera is required to join.** The candidate's video is shown only to the candidate: it is not
published to the room, stored, analysed or sent to any AI service. If the camera stops during an
interview, a warning offers to turn it back on and the interview continues.

The interviewer appears as a drawn character whose mouth opens with the loudness of its voice. It is
drawn in the browser, needs no extra service or key, and does not react to how answers are assessed.
With the stand-in voice (a tone) it only shows that the mouth follows the sound.

## Speech-to-text

`.env` defaults to `STT_PROVIDER=fake`, which writes "test utterance N" instead of your words and
needs no key. For real transcription set:

```
STT_PROVIDER=deepgram
STT_API_KEY=<your Deepgram key>
```

Then run `scripts\stop.ps1` and `scripts\start.ps1`. **With Deepgram, candidate audio is sent to
Deepgram**, so use test content only. If `.env.example` changed, copy the new settings into `.env`.

Turn detection and voice activity detection run locally; no LiveKit Cloud account is used.

Measure technical-term accuracy: read `backend/tests/audio/script.md` in a session, then
`cd backend; uv run python -m app.evaluation.accuracy <session_id>` (the ID is in `.local\logs\agent.err.log`
or `agent.log`).

## Interview: evaluation and voice

Both default to stand-ins (`LLM_PROVIDER=fake`, `TTS_PROVIDER=fake`): the interviewer's voice is a
tone, and answers are not really judged. For a real interview set in `.env`:

```
LLM_PROVIDER=anthropic
LLM_API_KEY=<your Anthropic key>
TTS_PROVIDER=deepgram
TTS_API_KEY=<your Deepgram key>
```

and restart. **Each question, its expected concepts and the candidate's answer are sent to
Anthropic; interviewer text is sent to Deepgram.** Results are practice feedback, never a hiring
decision.

Questions live in `backend/app/config/profiles/senior_java.yaml` (currently placeholders). After
editing, run `cd backend; uv run python -m app.seed`; new sessions use the new questions.

Check stored interviews (completion, limits, response delay):
`cd backend; uv run python -m app.evaluation.run_check`.

Try the evaluator on typed answers with `backend/tests/data/sample_answers.yaml` and
`POST /api/v1/sessions/{id}/evaluations`.

## Report and cost

When an interview ends, use **View report**, or open `http://127.0.0.1:5173/report/<session id>`
(JSON: `/api/v1/sessions/<id>/report`). **There is no access control: anyone who can use this
machine can open any report**, including the assessment.

Prices are in `backend/app/config/pricing.yaml`. A model without a price shows as unknown, not
zero. After editing, restart the API and agent, then run
`cd backend; uv run python -m app.telemetry.recompute` to update stored sessions.

## Test

```powershell
cd backend; uv run pytest      # needs the interview_test database
cd frontend; npm test
```
