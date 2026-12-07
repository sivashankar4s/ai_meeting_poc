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
    await recorder.on_provider_error("STT", "fake", "fake-stt")
    await recorder.on_failure()
    first, second = await rows(factory)
    assert (first.capability, first.provider, first.model, first.outcome) == ("STT", "fake", "fake-stt", "OK")
    assert first.audio_seconds == 3.5 and first.latency_ms == 400 and first.turn_id
    assert first.estimated_cost_usd == 0 and first.attempt == 1  # stand-ins cost nothing
    assert second.outcome == "ERROR" and second.attempt == 1
    assert events[-1] == {"type": "error", "code": "stt_failed"}


class Metrics:
    characters_count, audio_duration, ttfb = 40, 1.5, 0.2


def recorder_for(factory, sid):
    async def publish(event):
        pass

    return TranscriptRecorder(factory, sid, publish, "fake", "fake-stt")


async def test_every_speech_row_before_a_turn_is_linked_to_it(factory):
    sid = await make_session(factory)
    recorder = recorder_for(factory, sid)
    await recorder.on_usage(1.0)
    await recorder.on_usage(2.0)
    now = time.time()
    await recorder.on_turn("an answer", 0.9, now - 2, now, 0.4)
    first, second = await rows(factory)
    assert first.turn_id == second.turn_id and first.turn_id
    assert (first.latency_ms, second.latency_ms) == (None, 400)


async def test_each_retry_is_its_own_row_with_the_turn(factory):
    sid = await make_session(factory)
    recorder = recorder_for(factory, sid)
    now = time.time()
    await recorder.on_turn("an answer", 0.9, now - 2, now, None)
    async with factory() as db:
        from app.persistence import turns
        turn = (await turns.list_turns(db, sid))[0].id
    for _ in range(3):
        await recorder.on_provider_error("TTS", "fake", "fake-tts", turn)
    await recorder.on_speech("fake", "fake-tts", Metrics(), turn)
    await recorder.on_provider_error("TTS", "fake", "fake-tts", turn)  # a new line starts at 1
    stored = await rows(factory)
    assert [(r.outcome, r.attempt) for r in stored] == [
        ("ERROR", 1), ("ERROR", 2), ("ERROR", 3), ("OK", 1), ("ERROR", 1)]
    assert all(r.turn_id == turn for r in stored)


async def test_attempts_restart_for_the_next_line_even_if_every_line_fails(factory):
    sid = await make_session(factory)
    recorder = recorder_for(factory, sid)
    now = time.time()
    await recorder.on_turn("one", 0.9, now - 2, now, None)
    await recorder.on_turn("two", 0.9, now - 1, now, None)
    async with factory() as db:
        from app.persistence import turns
        first, second = [t.id for t in await turns.list_turns(db, sid)]
    for turn in (first, first, second, second):
        await recorder.on_provider_error("TTS", "fake", "fake-tts", turn)
    assert [r.attempt for r in await rows(factory)] == [1, 2, 1, 2]
