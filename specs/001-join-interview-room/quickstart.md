# Quickstart: Validate Joining a Room

Setup as in the [shared quickstart](../000-overview/quickstart.md). No STT, LLM or TTS keys are needed.

| Check | Do | Expect |
|---|---|---|
| Join | Create a session, accept the notice, join, allow the mic | Greeting clip heard; "microphone detected" shown after speaking; status JOINED |
| Denied mic | Block the microphone, join, then allow and retry | Error and retry; status stays CREATED until success |
| No consent | Call `join` without consent | 400 |
| Refused | Join an ended or unknown session | 409 or 404 with a clear message |
| No agent | Stop the worker, join | Error after 20 s; status FAILED |
| Short drop | Disable the network for 10 s | Reconnect banner, then live again |
| Long drop | Disable for over 60 s | Status FAILED, `connection_lost` |
| Secrets | Search the built frontend and network responses for the API secret | Not found |
| Time | From opening the app to the greeting | Under 1 minute |

For the network checks, a drop must affect the media connection. With everything on one machine,
toggling Wi-Fi may not; restarting the LiveKit server or using a second device may be needed.

Automated: `cd backend; uv run pytest` and `cd frontend; npm test`.
