# Quickstart: Validate the Interview

Needs Deepgram and Anthropic keys.

| Check | Do | Expect |
|---|---|---|
| Evaluator | POST saved strong, partial, wrong, empty answers | Matching assessments, valid structure |
| Full run | Answer all 5 | Voice and text questions; COMPLETED `all_questions_done` |
| Follow-up limit | Give partial answers throughout | Never more than 1 follow-up per question |
| Silence | Say nothing | Repeats, then not demonstrated, moves on |
| End early | Press end | ENDED_BY_CANDIDATE, turns kept |
| Time limit | Duration 1 minute | COMPLETED `time_expired` |
| LLM failure | Fake adapter timeout and invalid output | One retry, NOT_ASSESSED, continues |
| TTS failure | Fake adapter failure | Question shown as text, retry works |
| Reliability | 10 full runs | At least 9 complete (SC-002) |
| Latency | Read TurnLatency | p90 at most 5 s, or recorded as missed |
