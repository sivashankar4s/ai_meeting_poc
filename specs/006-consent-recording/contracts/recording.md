# Contract: Recording

- Settings: `ENABLE_RECORDING=false` default, `S3_ENDPOINT`, `S3_BUCKET`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`.
- GET `/profiles` response is unchanged; add GET `/config` returning `{recording_enabled}` so the UI shows the checkbox only when enabled.
- `join` takes `consent_recording` (default false); ignored when disabled.
- Report field `recording {status}`; no download link.
