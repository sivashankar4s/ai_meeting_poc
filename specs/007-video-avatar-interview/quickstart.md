# Quickstart: Validate the Video Interview

**Needs**: services running (`scripts/start.ps1`), a camera and microphone. Stand-in providers are
enough except for judging lip sync, which needs the real voice (the stand-in is a tone).

**Automated**: `npm test` and `npm run build` in `frontend/`; `uv run pytest tests/unit/test_tokens.py` in `backend/`.

| Check | Do | Expect |
|---|---|---|
| Notice | Open the join screen | Camera requirement and handling stated |
| Blocked, missing, busy | Deny the camera; disable it; open it elsewhere first | Cannot join, matching message, retry works, no session created |
| Self-view | Join normally | Own video shown, character present and labelled |
| Lip sync | Listen to greeting, a question, a follow-up, closing | Mouth moves with the voice, closed otherwise (SC-012) |
| Camera lost | Unplug or withdraw permission mid-interview | Warning, restore button, interview continues |
| Release | End the interview, and separately leave early | Camera indicator goes off |
| Voice failure | Set `TTS_VOICE=fail` with the stand-in voice | Text shown, mouth stays closed |
| Character unavailable | Block audio analysis in a test run | Message shown, interview continues |
| Hidden tab, reconnect | Switch tabs; interrupt the connection | Video and character resume |
| No video leaves | Inspect room participants and stored data during a run | Candidate publishes audio only (SC-015) |
| Response time | `uv run python -m app.evaluation.run_check` with and without this feature | Within SC-014 |
| People | 5 test candidates answer "did the mouth match the speech?" | At least 4 say yes (SC-013) |
