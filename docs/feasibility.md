# AI Mock Interview POC: Feasibility Report (draft, 2026-12-08)

## Conclusion so far

**An AI can run a spoken technical mock interview from start to finish. We have not yet shown that
its assessment is good enough to rely on.**

- One interview with real speech and AI services completed all its questions. The interviewer
  started replying within 5 seconds every time (8 of 8 turns).
- A 10-minute interview is estimated to cost **about $0.20** with the stronger AI model, or
  **about $0.11** with the cheaper one, excluding our own servers.
- Assessment quality, transcription accuracy and voice quality still need people to judge them.

This is practice feedback for candidates. It must not drive hiring or rejection decisions.

**How to read the labels:** *Measured* means observed with the real services. *Stand-in* means
tested with simulated services, which shows the software works but nothing about quality, speed or
cost. *Estimated* means calculated from stated assumptions. *Not measured* means no evidence yet.

## What was built and how it was tried

A candidate joins from a desktop browser, hears questions, answers by voice, and gets up to one
follow-up per question. A report then shows the transcript, assessments and cost.

Video was added on 8 December, after the real interviews described below: the candidate must have a
camera, which only they see, and the interviewer appears as an animated character.

| Part | Service used |
|---|---|
| Live audio | LiveKit, self-hosted on one Windows machine |
| Speech to text | Deepgram Nova-3 |
| Assessing answers | Anthropic Claude (Opus 5.5 live; Opus 5.5 and Haiku 5.5 compared) |
| Interviewer voice | Deepgram Aura-2 |

The evidence is thin in one respect: **only one complete interview used the real services** (7
December, 154 seconds, 5 questions and 3 follow-ups), plus one ended after 29 seconds. Both used
placeholder questions.

## Findings

### Media integration

| Finding | Basis |
|---|---|
| Joining, hearing the greeting and microphone detection work; ready in under 2 s once servers run | Stand-in, and the greeting confirmed by a person |
| Refused entry, denied microphone, missing interviewer and long disconnection behave as designed | Stand-in |
| 10 of 10 consecutive full interviews completed with no follow-up or question limit broken | Stand-in |
| A short network drop and reconnection | Not measured end to end |
| Behaviour over a real network, on other devices or with several interviews at once | Not measured |

### Video and animated interviewer

| Finding | Basis |
|---|---|
| The mouth follows the voice, starting within 20 ms and stopping within 70 ms (target 200 ms) | Browser test with a recorded greeting, not in an interview |
| The candidate's video never reaches the server; only the microphone is sent | Browser test with a fake camera, and enforced by the room access rules |
| No added provider cost: the character is drawn in the candidate's browser | By design |
| Whether people find the lip sync convincing (target 4 of 5) | Not measured |
| Behaviour with real cameras, and effect on response time | Not measured |

The character is deliberately simple. Its mouth opens and closes with volume and does not form
letter shapes. If a lifelike interviewer is needed, a hosted avatar service would have to be
assessed for cost and delay.

### Transcription accuracy

**Not measured.** Real speech was transcribed, but nobody has compared it with what was said. The
target is 90% of technical terms for clear speech. A reading script and a scoring command exist, so
this needs one person for about 15 minutes (clear, paused and noisy readings).

### Assessment quality and consistency

20 written answers, each assessed 3 times by each model (measured, 8 December):

| | Opus 5.5 | Haiku 5.5 |
|---|---|---|
| Agreed with the expected result | 100% | 92% |
| Same result all 3 times | 100% | 95% |
| Failed or unusable replies | 0% | 0% |

**These agreement figures do not show the target (80% agreement with a competency lead) is met.**
The expected results were written by an AI assistant, not a competency lead, the questions are
placeholders, and the answers are short, tidy text and not transcribed speech. Real agreement is
likely to be lower.

Haiku differed on two answers. It rated a vague answer as strong all three times, which is the
lenient kind of error. It also twice marked "I'm not sure" as incorrect rather than not
demonstrated.

Human oversight stays necessary: a reviewer should read the transcript beside any assessment.

### Voice quality

**Not measured.** Nobody has rated the interviewer's voice, including how it pronounces technical
terms. The voice started playing about 0.3 s after it was requested (measured).

### Response time

Time from the candidate finishing to the interviewer starting to speak, in the one real interview:

| Figure | Value | Basis |
|---|---|---|
| Range over 8 turns | 2.5 to 4.6 s | Measured |
| Turns within the 5 s target (target: 90%) | 8 of 8 | Measured, too few to conclude |
| Of which assessing the answer (Opus 5.5) | about 3.1 s typical, 3.4 s slow cases | Measured |
| Of which waiting to be sure the candidate has finished | about 0.8 s | Configured |

Assessment is the largest part, and the margin under 5 s is small. In the written-answer test,
Haiku was about 0.4 s faster typically and 0.8 s faster in slow cases (measured outside an
interview).

### Cost per interview

Estimate for 10 minutes (**estimated** from measured usage and public prices):

| Item | Assumption | With Opus 5.5 | With Haiku 5.5 |
|---|---|---|---|
| Speech to text | 10 minutes at $0.0061 per minute | $0.061 | $0.061 |
| Interviewer voice | 1,500 characters at $0.030 per 1,000 | $0.045 | $0.045 |
| Assessment | 10 answers at the measured $0.0090 or $0.0002 each | $0.090 | $0.002 |
| **Total** | | **about $0.20** | **about $0.11** |

Pricing assumptions:
- Speech to text is billed for the whole interview, not just while the candidate talks (measured:
  157 s of audio billed for a 154 s interview).
- The speech-to-text price is promotional with no end date. At the earlier price the totals rise by
  about $0.03.
- The measured interview used 1,014 voice characters with short placeholder questions. 1,500 allows
  for longer real ones.
- Live audio server, database, computing and staff time are excluded.
- Deepgram prices were read on 7 December; Claude prices match its public pricing page.
- Nothing has been checked against a vendor invoice or usage dashboard.

The complete real interview (2.6 minutes) cost an estimated $0.11 from its recorded usage.

## Ways to reduce cost and delay

None of these have been tried.

| Idea | Likely effect | Check first |
|---|---|---|
| Use Haiku 5.5 for assessment | Removes most of the $0.09 assessment cost and some delay | Its leniency, with a competency lead's labels |
| Stop sending audio to speech to text while the interviewer speaks | Up to about a third off speech-to-text cost (the interviewer spoke for 56 of 157 s) | That words at the start of an answer are not lost |
| Generate the fixed questions' audio once and reuse it | Saves part of the voice cost and 0.3 s on those turns | Worth it only at volume |
| Shorten the wait for end of speech | Less than 0.8 s off each reply | That thinking pauses are not cut off |

## Limitations

- Questions are placeholders, so no result reflects a real interview's difficulty.
- The candidate cannot interrupt the interviewer.
- A phrase still being spoken when the session ends is not stored.
- If the interviewer process restarts, the session fails and cannot be resumed.
- The cost of an assessment cancelled because the candidate resumed speaking is not captured.
- No login or access control: anyone with access to the machine can open any report.
- Optional recording is not built.
- A camera is required, which excludes candidates without one.
- Only one vendor has been tried for each speech service. Changing between real and stand-in
  services needs only configuration; changing vendor needs a new adapter.

## Recommendations

**Before deciding whether to continue** (needs people, no new software):
1. A competency lead supplies real questions and labels a set of answers, ideally transcribed from
   speech. This is the deciding test.
2. Read the transcription script aloud and score it.
3. Run at least 10 real 10-minute interviews, to measure response time and completion, and compare
   cost with the vendors' dashboards.
4. Have two or three listeners rate the voice, and five test candidates judge the lip sync.

**Before any production use:**
- Login, access control, and rules for how long recordings and transcripts are kept.
- Reconsider the camera requirement, including accessibility, since the interview does not use the
  video.
- Candidate consent wording and data-processing terms with each vendor reviewed.
- Human review of every assessment, and checks for unfair results across accents.
- A deployment that works over real networks, load testing, monitoring and recovery of
  interrupted sessions.
- A cost model that includes hosting.

## Sources

Milestone results `m1-results.md` to `m4-results.md` and `m6-results.md`; the model comparison in
`comparison-results/llm-20261208T050312Z-0c72.md`; and usage and timing stored in the local
database for session `8e216993`. The M3 and M4 documents were written before that session and say
no real services had been used.
