# Research: Recording

## 1. Method
- Decision: agent writes candidate audio to a temporary WAV file and uploads after the session.
- Alternative: LiveKit Egress; needs more services. Frame-access API to confirm in a spike.
- Only candidate audio; no video and no interviewer track.

## 2. Storage
- Decision: any S3-compatible endpoint from settings; choose and check the local test server's licence and availability when starting.
- Delete the temporary file after a successful upload; on failure keep it and mark FAILED.

## 3. Consent and retention
- Decision: a separate unticked checkbox, stored with time; deletion is manual in this POC, documented in the README.
