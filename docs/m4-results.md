# M4 Results: Interview Report and Cost (2026-12-07)

**All sessions used stand-in providers, so recorded costs are zero and prove only that the
bookkeeping works.** The cost figures below are an estimate from public prices, not a measurement.

## Checks

| Check | Result |
|---|---|
| Report after a completed interview, in headless Chrome | Pass |
| Report after ending early | Pass: remaining questions shown as not asked |
| Report after a failure (stand-in speech-to-text failure) | Pass: FAILED `stt_failed`, failure listed |
| Report while running | 409 as expected |
| Missing price | Pass: cost unknown, report marked incomplete; restored and recomputed |
| Reconciliation with the agent log (SC-008) | Pass: LLM 9, speech-to-text 12, text-to-speech 14 calls in both |

## Estimated cost of one 10-minute interview

| Capability | Assumption | Opus 5.5 | Haiku 5.5 |
|---|---|---|---|
| Speech-to-text | 10 audio minutes at $0.0048 + $0.0013 keyterm add-on | $0.061 | $0.061 |
| Text-to-speech | about 1,500 characters at $0.030 per 1,000 | $0.045 | $0.045 |
| LLM | 10 calls of 1,200 input and 500 output tokens | $0.148 | $0.004 |
| **Total** | | **about $0.25** | **about $0.11** |

Not measured, and likely to move the result:
- LLM token counts are assumed. Output includes the model's thinking tokens.
- Retries and cancelled evaluations add calls.
- The speech-to-text rate is promotional; at the previous $0.0077 base rate that line is $0.090.
- Prices: Deepgram page read 2026-12-07; Claude prices from a reference dated 2026-11-03.
- Self-hosted media server, database and compute are excluded.

## Found along the way
- Speech-to-text receives silence while the interviewer speaks, so it is billed for nearly the whole
  interview.
- An interviewer line cut off by the end of a session was not stored. Fixed, with a test.

## Not run
- T020: a real interview compared with the Deepgram and Anthropic usage dashboards.
