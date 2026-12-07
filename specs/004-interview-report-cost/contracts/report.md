# Contract: Report

GET `/sessions/{id}/report`, body as in the [shared API](../../000-overview/contracts/api.md). 404 unknown, 409 not final.

Added fields: `session.role`, `assumptions[]`, `notice` ("AI-generated assessment; not for hiring decisions").
Questions not asked appear with status NOT_ASKED. NOT_ASSESSED is shown as such, never as a low score.
