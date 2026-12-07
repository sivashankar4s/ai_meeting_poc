import pytest

from app.persistence.models import InterviewSession
from app.sessions import lifecycle
from tests.helpers import make_session


async def state(factory, sid):
    async with factory() as db:
        row = await db.get(InterviewSession, sid)
        return row.status, row.end_reason, row.started_at


@pytest.mark.parametrize("reason", ["all_questions_done", "time_expired"])
async def test_start_and_complete(factory, reason):
    sid = await make_session(factory)
    async with factory() as db:
        assert not await lifecycle.start(db, sid)  # not joined yet
        await lifecycle.mark_joined(db, sid)
        assert await lifecycle.start(db, sid)
        assert await lifecycle.complete(db, sid, reason)
        assert not await lifecycle.end_by_candidate(db, sid)
        assert not await lifecycle.fail(db, sid, "stt_failed")
    status, why, started = await state(factory, sid)
    assert (status, why) == ("COMPLETED", reason) and started


async def test_running_interview_can_end_or_fail_but_not_as_agent_unavailable(factory):
    for action, expected in (("end", "ENDED_BY_CANDIDATE"), ("fail", "FAILED")):
        sid = await make_session(factory)
        async with factory() as db:
            await lifecycle.mark_joined(db, sid)
            await lifecycle.start(db, sid)
            assert not await lifecycle.fail(db, sid, "agent_unavailable")
            if action == "end":
                assert await lifecycle.end_by_candidate(db, sid)
            else:
                assert await lifecycle.fail(db, sid, "stt_failed")
        assert (await state(factory, sid))[0] == expected
