import uuid

from tests.conftest import SECRET


async def new_session(client, ref="test-001"):
    profile = (await client.get("/profiles")).json()[0]
    return await client.post("/sessions", json={"profile_id": profile["id"], "candidate_ref": ref})


async def join(client, sid, consent=True):
    return await client.post(f"/sessions/{sid}/join", json={"consent_ai_processing": consent})


async def test_profiles_lists_sample(client):
    body = (await client.get("/profiles")).json()
    assert body[0]["role"] == "Senior Java Developer"
    assert "questions" not in body[0]


async def test_create_and_status(client):
    res = await new_session(client)
    assert res.status_code == 201
    assert res.json()["status"] == "CREATED"
    status = (await client.get(f"/sessions/{res.json()['id']}")).json()
    assert status["status"] == "CREATED" and status["end_reason"] is None


async def test_create_rejects_bad_input(client):
    assert (await new_session(client, "")).status_code == 422
    assert (await new_session(client, "x" * 65)).status_code == 422
    res = await client.post("/sessions", json={"profile_id": str(uuid.uuid4()), "candidate_ref": "a"})
    assert res.status_code == 404 and res.json()["error"]["code"] == "profile_not_found"


async def test_join_returns_token_without_secret(client, gateway):
    sid = (await new_session(client)).json()["id"]
    res = await join(client, sid)
    assert res.status_code == 200
    assert {"livekit_url", "token", "room_name", "expires_at"} <= res.json().keys()
    assert SECRET not in res.text
    assert gateway.rooms == [res.json()["room_name"]]


async def test_join_errors(client, gateway):
    sid = (await new_session(client)).json()["id"]
    res = await join(client, sid, consent=False)
    assert res.status_code == 400 and res.json()["error"]["code"] == "consent_required"
    res = await join(client, uuid.uuid4())
    assert res.status_code == 404 and res.json()["error"]["code"] == "session_not_found"
    gateway.fail = True
    res = await join(client, sid)
    assert res.status_code == 503 and res.json()["error"]["code"] == "media_unavailable"
    await client.post(f"/sessions/{sid}/end", json={"reason": "candidate"})
    res = await join(client, sid)
    assert res.status_code == 409 and res.json()["error"]["code"] == "session_ended"


async def test_end_by_candidate_is_repeatable(client, gateway):
    sid = (await new_session(client)).json()["id"]
    for _ in range(2):
        res = await client.post(f"/sessions/{sid}/end", json={"reason": "candidate"})
        assert res.status_code == 200 and res.json()["status"] == "ENDED_BY_CANDIDATE"
    # a later, different reason does not overwrite a final state
    res = await client.post(f"/sessions/{sid}/end", json={"reason": "agent_unavailable"})
    assert res.json()["status"] == "ENDED_BY_CANDIDATE"
    assert gateway.deleted


async def test_end_agent_unavailable_fails_session(client):
    sid = (await new_session(client)).json()["id"]
    res = await client.post(f"/sessions/{sid}/end", json={"reason": "agent_unavailable"})
    assert res.json()["status"] == "FAILED" and res.json()["end_reason"] == "agent_unavailable"
    assert (await client.post(f"/sessions/{sid}/end", json={"reason": "other"})).status_code == 422
