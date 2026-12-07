from sqlalchemy import select

from app.persistence.models import InterviewSession, RoleProfile, SessionStatus
from app.sessions import lifecycle, service


async def make(db):
    profile = (await db.execute(select(RoleProfile))).scalars().first()
    return (await service.create_session(db, profile.id, "t")).id


async def test_joined_then_ended(factory):
    async with factory() as db:
        sid = await make(db)
        assert await lifecycle.mark_joined(db, sid)
        assert not await lifecycle.mark_joined(db, sid)
        assert await lifecycle.end_by_candidate(db, sid)
        row = await db.get(InterviewSession, sid, populate_existing=True)
        assert row.status == SessionStatus.ENDED_BY_CANDIDATE and row.end_reason == "candidate"
        assert row.joined_at and row.ended_at and row.duration_seconds >= 0


async def test_failures_and_final_states(factory):
    async with factory() as db:
        for reason in ("agent_unavailable", "connection_lost"):
            sid = await make(db)
            assert await lifecycle.fail(db, sid, reason)
            assert not await lifecycle.mark_joined(db, sid)
            assert not await lifecycle.end_by_candidate(db, sid)
            assert not await lifecycle.fail(db, sid, "other")
            row = await db.get(InterviewSession, sid, populate_existing=True)
            assert row.status == SessionStatus.FAILED and row.end_reason == reason


async def test_profile_snapshot_is_stored(factory):
    async with factory() as db:
        row = await db.get(InterviewSession, await make(db))
        assert row.profile_snapshot["question_count"] == 5
        assert len(row.profile_snapshot["questions"]) == 5
