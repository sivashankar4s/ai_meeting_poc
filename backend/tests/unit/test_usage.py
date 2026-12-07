import time

from sqlalchemy import select

from app.agents.transcription import TranscriptRecorder
from app.persistence.models import ProviderUsage
from tests.helpers import make_session


async def rows(factory):
    async with factory() as db:
        return list((await db.execute(select(ProviderUsage).order_by(ProviderUsage.created_at))).scalars())


async def test_usage_rows_and_failure(factory):
    sid, events = await make_session(factory), []

    async def publish(event):
        events.append(event)

    recorder = TranscriptRecorder(factory, sid, publish, "fake", "fake-stt")
    await recorder.on_usage(3.5)
    now = time.time()
    await recorder.on_turn("an answer", 0.9, now - 2, now, 0.4)
    await recorder.on_failure()
    first, second = await rows(factory)
    assert (first.capability, first.provider, first.model, first.outcome) == ("STT", "fake", "fake-stt", "OK")
    assert first.audio_seconds == 3.5 and first.latency_ms == 400 and first.turn_id
    assert first.estimated_cost_usd == 0 and first.attempt == 1  # stand-ins cost nothing
    assert second.outcome == "ERROR" and second.attempt == 3
    assert events[-1] == {"type": "error", "code": "stt_failed"}
