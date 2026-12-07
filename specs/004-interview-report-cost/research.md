# Research: Report and Cost

## 1. When cost is computed
- Decision: compute per usage row at write time and store it, with the price date; a recompute command updates rows after price changes.
- Alternative: compute on read; history would silently change.

## 2. Price units
- Decision: LLM per million input, output and cache-read tokens; STT per audio minute; TTS per thousand characters; decimal arithmetic.
- LLM tokens come from the response usage; include every attempt, including failed ones that report usage.
- Missing price: cost null and `cost_complete=false`.

## 3. Candidate-hosted infrastructure
- Decision: LiveKit and database costs are excluded (self-hosted) and listed as an assumption in the report.

## 4. Format
- Decision: JSON endpoint plus a plain web page. No PDF.

## 5. Prices and billing basis (T002, 2026-12-07)
- Deepgram (public pricing page): Nova-3 monolingual streaming $0.0048/min, labelled promotional (was $0.0077), no end date; Keyterm Prompting add-on $0.0013/min; Aura-2 $0.030 per 1,000 characters. Pay-as-you-go. STT is billed per second of processed audio.
- **STT billing covers nearly the whole interview**: while the interviewer speaks, LiveKit sends silence to speech-to-text instead of the candidate's audio (checked in `agent_activity.push_audio`), so audio duration, and cost, grow with session length rather than with how much the candidate talks.
- Claude prices come from a cached reference dated 2026-11-03.
