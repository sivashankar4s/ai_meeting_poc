# M3 Results: Adaptive Voice Interview (2026-12-07)

**All runs used stand-in speech-to-text, evaluator and voice, and placeholder questions. They show
the interview flow works. They say nothing about assessment quality, voice quality, real latency or
cost.**

| Check | Result |
|---|---|
| Full interview in headless Chrome, voice and text questions | Pass: 5 questions, COMPLETED `all_questions_done` |
| Follow-up limit | Pass: never more than 1 per question |
| Silence | Pass: 2 repeats, NOT_DEMONSTRATED, no LLM call |
| End early | Pass: ENDED_BY_CANDIDATE, data kept |
| Time limit (0.3 min) | Pass: COMPLETED `time_expired`, remaining questions NOT_ASKED |
| Evaluator timeouts | Pass: one retry, NOT_ASSESSED, interview continues |
| 10 consecutive full interviews (SC-002) | Pass: 10/10, 0 limit violations, response delay p90 0.86 s over 87 turns |
| End while the interviewer is speaking | Pass after fixing an unhandled browser stream error |
| Voice failure | Pass: question shown as text, retry button offered |
| Claude request format, refusal and error handling | Pass against a mock server only |
| Keys and expected concepts absent from browser events and build | Pass |
| Response delay with stand-ins | about 0.85 s, which is mostly the 0.8 s end-of-turn wait |

## Not run
- Real Claude evaluation (T019): no Anthropic key.
- Real questions (T039) and a person taking a real interview (T040).
- Real response delay against the 5 s target. Real STT, LLM and TTS calls add to the 0.85 s.
- A candidate pausing mid-answer or resuming during evaluation with real speech (unit tests only).

## Behaviour to know about
- The candidate cannot interrupt the interviewer; speech during a question is not part of the answer.
- A half-spoken phrase at the end of a session is shown but not stored.
- A cancelled evaluation (candidate resumed speaking) is recorded as a failed LLM call with unknown
  tokens, so real cost for it is not captured.
- If the agent process restarts mid-interview the session is marked FAILED, not resumed.
