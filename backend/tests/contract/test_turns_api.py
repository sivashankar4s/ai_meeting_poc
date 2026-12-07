import uuid

from tests.contract.test_sessions_api import new_session

BODY = {"speaker": "CANDIDATE", "kind": "ANSWER", "text": "hello",
        "started_at": "2026-12-04T10:00:00Z", "ended_at": "2026-12-04T10:00:02Z"}


async def test_save_turn(client):
    sid = (await new_session(client)).json()["id"]
    first = await client.post(f"/sessions/{sid}/turns", json=BODY)
    assert first.status_code == 201 and first.json()["sequence"] == 1
    assert (await client.post(f"/sessions/{sid}/turns", json=BODY)).json()["sequence"] == 2


async def test_save_turn_errors(client):
    sid = (await new_session(client)).json()["id"]
    assert (await client.post(f"/sessions/{uuid.uuid4()}/turns", json=BODY)).status_code == 404
    for bad in ({**BODY, "text": ""}, {**BODY, "speaker": "OTHER"}, {**BODY, "kind": "X"},
                {**BODY, "started_at": "2026-12-04T10:00:00"}):
        assert (await client.post(f"/sessions/{sid}/turns", json=bad)).status_code == 422
    await client.post(f"/sessions/{sid}/end", json={"reason": "candidate"})
    res = await client.post(f"/sessions/{sid}/turns", json=BODY)
    assert res.status_code == 409 and res.json()["error"]["code"] == "session_ended"
