# Data Model: Adaptive Voice Interview

Definitions, state table and next-step rules are in the [shared data model](../000-overview/data-model.md).

Added here: **AnswerEvaluation**, **QuestionProgress**, **TurnLatency**; `ConversationTurn.question_id`.
Transitions added: JOINED to IN_PROGRESS; IN_PROGRESS to COMPLETED (`all_questions_done`, `time_expired`), ENDED_BY_CANDIDATE, FAILED.
The silence case stores NOT_DEMONSTRATED without an LLM call.
At the end, unasked questions stay NOT_ASKED.
