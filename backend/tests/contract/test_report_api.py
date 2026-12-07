import uuid

from tests.conftest import SECRET
from tests.contract.test_sessions_api import new_session
from tests.report_data import seeded


async def test_report(client, factory):
    sid = await seeded(factory)
    res = await client.get(f"/sessions/{sid}/report")
    assert res.status_code == 200
    assert {"session", "profile", "questions", "transcript", "usage", "latency", "failures",
            "assumptions", "notice"} <= res.json().keys()
    assert SECRET not in res.text


async def test_report_errors(client):
    assert (await client.get(f"/sessions/{uuid.uuid4()}/report")).status_code == 404
    sid = (await new_session(client)).json()["id"]
    res = await client.get(f"/sessions/{sid}/report")
    assert res.status_code == 409 and res.json()["error"]["code"] == "session_not_final"
