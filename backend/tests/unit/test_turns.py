import asyncio
from datetime import UTC, datetime

from app.persistence import turns
from tests.helpers import make_session


async def add(factory, sid, text="hello", kind="ANSWER"):
    async with factory() as db:
        at = datetime.now(UTC)
        return await turns.add_turn(db, sid, "CANDIDATE", kind, text, at, at)


async def test_sequence_is_gap_free_under_concurrency(factory):
    sid = await make_session(factory)
    await asyncio.gather(*(add(factory, sid, f"t{i}") for i in range(10)))
    async with factory() as db:
        rows = await turns.list_turns(db, sid)
    assert [r.sequence for r in rows] == list(range(1, 11))
    assert all(r.started_at.utcoffset().total_seconds() == 0 for r in rows)
    assert all(r.question_id is None for r in rows)


async def test_empty_text_stores_no_answer(factory):
    sid = await make_session(factory)
    assert await add(factory, sid, "   ") is None
    async with factory() as db:
        assert await turns.list_turns(db, sid) == []
