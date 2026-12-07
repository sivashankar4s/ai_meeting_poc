import time

from app.agents.transcription import TranscriptRecorder
from app.agents.unclear import RepeatTracker
from app.persistence import turns
from tests.helpers import make_session


def test_repeat_limit_and_reset():
    t = RepeatTracker()
    assert [t.assess("", None) for _ in range(3)] == ["repeat", "repeat", "move_on"]
    assert t.assess("mumble", 0.2) == "repeat"
    assert t.assess("a clear answer", 0.9) == "accept"
    assert t.assess("", None) == "repeat"
    assert t.assess("no confidence reported", None) == "accept"


async def test_unclear_speech_asks_again_without_scoring(factory):
    sid, events = await make_session(factory), []

    async def publish(event):
        events.append(event)

    recorder = TranscriptRecorder(factory, sid, publish, "fake", "fake-stt")
    now = time.time()
    await recorder.on_turn("mumble", 0.1, now - 1, now, None)
    await recorder.on_no_transcript()
    await recorder.on_no_transcript()
    async with factory() as db:
        rows = await turns.list_turns(db, sid)
    assert [(r.speaker, r.kind) for r in rows] == [
        ("CANDIDATE", "ANSWER"), ("INTERVIEWER", "REPEAT_REQUEST"), ("INTERVIEWER", "REPEAT_REQUEST")]
    assert [e["type"] for e in events] == ["repeat_request", "repeat_request"]
