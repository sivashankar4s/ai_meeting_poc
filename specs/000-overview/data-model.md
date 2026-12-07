# Data Model

All IDs are UUIDs; all timestamps are UTC (`timestamptz`).

## RoleProfile
id, name, role, experience_years, topics[], duration_minutes (>0), question_count (>0),
max_followups_per_question (>=0), created_at.

## Question
id, profile_id, position (unique per profile), topic, text, expected_concepts[] (at least one).
A profile needs at least `question_count` questions. Seeded from a YAML file.

## InterviewSession
id, candidate_ref (test identifier), profile_id, profile_snapshot (JSON, so later edits do not change old reports),
status, end_reason, room_name (unique), consent_ai_at, created_at, joined_at, started_at, ended_at, duration_seconds.

## ConversationTurn (transcript only)
id, session_id, sequence (unique per session), speaker (CANDIDATE | INTERVIEWER),
kind (GREETING | QUESTION | FOLLOWUP | ANSWER | REPEAT_REQUEST | CLOSING),
question_id?, text, stt_confidence?, started_at, ended_at.

## AnswerEvaluation (no transcript text copied)
id, session_id, question_id, answer_turn_ids[], is_followup,
assessment (STRONG | PARTIALLY_CORRECT | INCORRECT | NOT_DEMONSTRATED | NOT_ASSESSED),
demonstrated_concepts[], missing_concepts[], rationale, confidence (0..1),
proposed_action (FOLLOW_UP | NEXT_QUESTION | REPEAT), applied_action, follow_up_question?,
model, error?, created_at.

## QuestionProgress
session_id, question_id, status (NOT_ASKED | ASKED | ANSWERED | SKIPPED), followups_used, repeats_used.

## ProviderUsage
id, session_id, turn_id?, capability (STT | LLM | TTS), provider, model, input_tokens?, output_tokens?,
cache_read_tokens?, audio_seconds?, characters?, latency_ms?, estimated_cost_usd?, attempt, outcome (OK | ERROR | TIMEOUT | REFUSED), created_at.

One row per attempt, retries included. `turn_id` is empty for usage that belongs to no turn (silence after the last
answer, speech-to-text failures, typed evaluations). `latency_ms` is empty for failed speech attempts and for all but
the newest speech-to-text row of a turn.

## TurnLatency
session_id, turn_id, speech_end_to_audio_ms.

## RecordingMetadata (optional)
id, session_id, storage_key, status (RECORDING | STORED | FAILED), consent_at, created_at.

## Session state transitions

| From | To | Trigger |
|------|----|---------|
| CREATED | JOINED | candidate connects to the room |
| JOINED | IN_PROGRESS | agent present and interview started |
| IN_PROGRESS | COMPLETED | end_reason `all_questions_done` or `time_expired` |
| CREATED, JOINED, IN_PROGRESS | ENDED_BY_CANDIDATE | candidate ends |
| CREATED, JOINED, IN_PROGRESS | FAILED | unrecoverable failure, agent never arrives, or reconnect grace (60 s) exceeded |

COMPLETED, ENDED_BY_CANDIDATE and FAILED are final. Any other transition is rejected.

## Next-step rules (application, not LLM)

1. Time expired or candidate ended: finish.
2. UNCLEAR: repeat while `repeats_used < 2`, else NOT_ASSESSED and next question.
3. FOLLOW_UP proposed, follow-up text present and `followups_used < max`: ask it.
4. Otherwise next question; after the last one, finish.

LLM failure after one retry: store NOT_ASSESSED with the error, then rule 4.
