# Contract: Join

Uses the [shared API](../../000-overview/contracts/api.md): GET `/profiles`, POST `/sessions`,
POST `/sessions/{id}/join`, GET `/sessions/{id}`, POST `/sessions/{id}/end`.

## Specifics
- `join` errors: 400 `consent_required`; 404 `session_not_found`; 409 `session_ended`; 503 `media_unavailable`.
- `end` body: `{reason: "candidate" | "agent_unavailable"}`. The first gives ENDED_BY_CANDIDATE, the second FAILED, accepted only before IN_PROGRESS.
- Responses never contain the LiveKit API secret or provider keys.

## Room (data topic `interview.events`, agent to browser)
- `{"type":"state","status":"JOINED"}`
- `{"type":"mic_detected"}` once the agent hears the candidate

## Browser screen states
`pre_join` (notice and consent) → `requesting_mic` → `connecting` → `waiting_for_agent` → `live`.
Side states: `mic_denied` (retry), `reconnecting`, `refused`, `agent_unavailable`, `ended`.
Microphone permission is requested before calling `join`, so a denial leaves the session untouched.

## Logs
JSON lines with `session_id`, `event`, UTC time; never tokens or keys.
