# Research: Join a Live Interview Room

Project-wide decisions are in [shared research](../000-overview/research.md). LiveKit points
below were checked against docs.livekit.io on 2026-12-04.

## 1. Agent dispatch
- Decision: register with `AgentServer` and `@server.rtc_session(agent_name="interviewer")`; embed `RoomConfiguration(agents=[RoomAgentDispatch(...)])` in the join token via `AccessToken.with_room_config`.
- Rationale: the agent joins only rooms the backend created a token for.
- Caveat (documented): token dispatch applies only when the room is first created. On join, if the room exists and has no agent, the backend creates a dispatch with `agent_dispatch.create_dispatch` after checking `list_dispatch`.
- Alternative: automatic dispatch to every room; less control.

## 2. Local LiveKit server
- Decision: try the server in Docker Compose first; fallback is the native Windows release run as `livekit-server --dev`.
- Documented: dev key `devkey`, secret `secret`, signal port 127.0.0.1:7880.
- Not documented in the pages checked: Docker on Windows, media (RTC) ports, node IP settings. The first M1 task is a spike that proves audio flows.

## 3. Proving two-way audio before TTS exists
- Decision: the agent plays a bundled short greeting clip, then sends `mic_detected` when it receives speech-level audio from the candidate.
- Rationale: feature 001 can be tested without STT/TTS keys or cost.
- Alternative: use TTS now; pulls feature 003 and a vendor into this feature.
- To confirm in the spike: the `AudioSource` frame push method and clip resampling.

## 4. Presence, reconnect and timeouts
- Decision: the browser client's automatic reconnect drives the banner. The agent watches the candidate's connect and disconnect and starts a 60 s grace timer; expiry sets FAILED (`connection_lost`).
- Agent absent: the browser waits 20 s after connecting, shows an error and reports `agent_unavailable`; the session becomes FAILED.
- To confirm in the spike: participant disconnect event names, and that the agent job stays alive during the grace period (a job ends when all participants leave, so `departure_timeout` or equivalent may need setting).

## 5. Tokens
- Decision: token valid 10 minutes for connecting, one room, publish microphone and data only; identity `candidate-<session id>`, so a second tab replaces the first.

## 6. Session creation without questions yet
- Decision: seed the sample Senior Java Developer profile with clearly marked placeholder questions. Real questions are needed for feature 003, not here.

## 7. Spike results (T006, 2026-12-04, livekit-server 1.13.11 native, livekit-agents 1.9.1)
- Docker Desktop did not run on this machine; the native server and a project-local PostgreSQL 16 instance (`.local/`, port 5433) are used.
- Verified with a scripted Python candidate (not a browser): agent starts, audio flows both ways, `participant_disconnected` fires, the agent stays in the room after the candidate leaves.
- Frames are pushed with `await AudioSource.capture_frame(AudioFrame)`; a 48 kHz mono 16-bit clip needs no resampling.
- **Changes section 1 and the T017/T022 wording**: the backend creates the room with `CreateRoomRequest(agents=[...], departure_timeout=90, empty_timeout=90)`; the token carries no room configuration.
