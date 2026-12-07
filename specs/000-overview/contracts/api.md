# HTTP API Contract (base `/api/v1`)

Served on 127.0.0.1 only; no authentication (FR-023). Errors: `{"error":{"code","message"}}`.
404 unknown session; 409 invalid state; 422 invalid body.

| Method and path | Request | Response |
|---|---|---|
| POST `/sessions` | `{profile_id, candidate_ref}` | 201 `{id, status:"CREATED", room_name}` |
| POST `/sessions/{id}/join` | `{consent_ai_processing: true, consent_recording?: bool}` | 200 `{livekit_url, token, room_name, expires_at}`; 400 without AI consent; allowed in CREATED, JOINED, IN_PROGRESS (rejoin) |
| POST `/sessions/{id}/start` | none | 200 session status; JOINED only |
| GET `/sessions/{id}` | | 200 `{id, status, end_reason, started_at, ended_at, current_question}` |
| POST `/sessions/{id}/turns` | `{speaker, kind, text, question_id?, started_at, ended_at}` | 201 `{id, sequence}` |
| POST `/sessions/{id}/evaluations` | `{question_id, answer_text, model?}` | 201 evaluation (schema in `evaluation-schema.md`); used for offline testing and model comparison |
| POST `/sessions/{id}/end` | `{reason:"candidate"\|"agent_unavailable"}` (the second gives FAILED, before IN_PROGRESS only) | 200 session status; repeat calls are harmless |
| GET `/sessions/{id}/report` | | 200 report; 409 while the session is not final |
| GET `/profiles` | | 200 list (added so the UI can create a session) |

Join token: short-lived (10 minutes to connect), limited to that one room, identity = candidate.

## Report body
`session {id, candidate_ref, status, end_reason, duration_seconds}`, `profile {role, experience_years, topics}`,
`questions[] {question_id, question, topic, status, answers[] {turn_id, text}, followups[] {turn_id, text},
evaluations[] {id, source: interview|typed, is_followup, assessment, demonstrated_concepts[], missing_concepts[],
rationale, confidence, proposed_action, applied_action, follow_up_question, answer_turn_ids[], model, error}}`, `transcript[]`,
`usage {by_capability {STT, LLM, TTS: {calls, unknown_cost_calls, units, avg_latency_ms, cost_usd}}, total_cost_usd, cost_complete, pricing_as_of}`,
`latency {turns, p90_ms}`, `failures[]`, `recording?`.
