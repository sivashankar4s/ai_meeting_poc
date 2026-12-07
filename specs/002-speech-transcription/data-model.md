# Data Model: Speech Transcription

Definitions are in the [shared data model](../000-overview/data-model.md). Added here:

- **ConversationTurn**: all fields; `question_id` stays empty until feature 003. `sequence` is assigned by the database per session, unique.
- **ProviderUsage**: all fields; capability STT now.

Rules: only final text is stored; empty text creates no ANSWER turn; a repeat request is stored as an interviewer turn of kind REPEAT_REQUEST; repeats capped at 2 per prompt.
Session state: stays JOINED (IN_PROGRESS arrives in 003).
