# Data Model: Join a Live Interview Room

Subset of the [shared data model](../000-overview/data-model.md). Only these are created now.

- **RoleProfile**, **Question**: as shared; seeded from YAML.
- **InterviewSession**: all shared fields.

## Transitions used here

| From | To | Set by | Trigger |
|---|---|---|---|
| CREATED | JOINED | agent | candidate present in the room |
| CREATED, JOINED | ENDED_BY_CANDIDATE | API | candidate leaves (`candidate`) |
| CREATED, JOINED | FAILED | API | `agent_unavailable` |
| CREATED, JOINED | FAILED | agent | `connection_lost` after 60 s |

IN_PROGRESS and COMPLETED arrive with feature 003. Updates are conditional on the current state;
final states never change. If the agent process dies, the session can stay non-final; the browser
error path covers the case where a candidate is waiting.

## Validation
- `candidate_ref` required, 1-64 characters, test identifier only.
- Joining requires AI processing consent; `consent_ai_at` is stored.
- Profile limits as in the shared model.
