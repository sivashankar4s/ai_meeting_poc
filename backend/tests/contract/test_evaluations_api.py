import uuid

from sqlalchemy import select

from app.persistence import turns
from app.persistence.models import InterviewSession
from app.sessions import lifecycle
from tests.contract.test_sessions_api import new_session


async def question(factory, sid):
    async with factory() as db:
        row = await db.get(InterviewSession, uuid.UUID(sid))
        return row.profile_snapshot["questions"][0]


async def test_evaluate_saved_answer(client, factory):
    sid = (await new_session(client)).json()["id"]
    q = await question(factory, sid)
    res = await client.post(f"/sessions/{sid}/evaluations",
                            json={"question_id": q["id"], "answer_text": "Equal objects have equal hash codes"})
    assert res.status_code == 201
    assert {"assessment", "demonstrated_concepts", "missing_concepts", "rationale", "confidence",
            "proposed_action", "follow_up_question", "model"} <= res.json().keys()
    bad = await client.post(f"/sessions/{sid}/evaluations",
                            json={"question_id": str(uuid.uuid4()), "answer_text": "x"})
    assert bad.status_code == 404 and bad.json()["error"]["code"] == "question_not_found"
    empty = await client.post(f"/sessions/{sid}/evaluations", json={"question_id": q["id"], "answer_text": ""})
    assert empty.status_code == 422


async def test_start_and_current_question(client, factory):
    sid = (await new_session(client)).json()["id"]
    assert (await client.post(f"/sessions/{sid}/start")).status_code == 409
    async with factory() as db:
        await lifecycle.mark_joined(db, uuid.UUID(sid))
    assert (await client.post(f"/sessions/{sid}/start")).json()["status"] == "IN_PROGRESS"
    q = await question(factory, sid)
    async with factory() as db:
        at = __import__("datetime").datetime.now(__import__("datetime").UTC)
        await turns.add_turn(db, uuid.UUID(sid), "INTERVIEWER", "QUESTION", q["text"], at, at,
                             question_id=uuid.UUID(q["id"]))
    res = await client.get(f"/sessions/{sid}")
    assert res.json()["current_question"] == {"question_id": q["id"], "text": q["text"]}
    assert q["expected_concepts"][0] not in res.text
