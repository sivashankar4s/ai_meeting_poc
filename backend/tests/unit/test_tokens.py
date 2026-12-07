import uuid

import jwt

from app.sessions.livekit import AGENT_NAME, LiveKitGateway
from tests.conftest import SECRET


def test_token_is_short_lived_and_narrow(settings):
    sid = uuid.uuid4()
    token, _ = LiveKitGateway(settings).create_token(sid, "room-a")
    claims = jwt.decode(token, SECRET, algorithms=["HS256"])
    assert claims["sub"] == f"candidate-{sid}"
    assert 0 < claims["exp"] - claims["nbf"] <= 600
    video = claims["video"]
    assert video["roomJoin"] and video["room"] == "room-a"
    assert video["canPublishSources"] == ["microphone"] and video["canPublishData"]
    assert not video.get("roomAdmin") and not video.get("roomCreate")


def test_room_request_dispatches_interviewer(settings):
    req = LiveKitGateway(settings).room_request("room-a")
    assert [a.agent_name for a in req.agents] == [AGENT_NAME] == ["interviewer"]
    assert req.departure_timeout >= 70 and req.empty_timeout >= 70
