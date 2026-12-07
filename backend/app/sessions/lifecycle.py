"""All session state changes. Each is a conditional update, so final states never change."""

import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.models import FINAL_STATES, InterviewSession, SessionStatus, now
from app.telemetry.logging import log

BEFORE_END = (SessionStatus.CREATED, SessionStatus.JOINED)


async def _transition(db: AsyncSession, session_id: uuid.UUID, allowed, target, reason=None) -> bool:
    values: dict = {"status": target}
    if target == SessionStatus.JOINED:
        values["joined_at"] = now()
    if target == SessionStatus.IN_PROGRESS:
        values["started_at"] = now()
    if target in FINAL_STATES:
        ended = now()
        joined = await db.scalar(
            select(InterviewSession.joined_at).where(InterviewSession.id == session_id)
        )
        values.update(
            end_reason=reason,
            ended_at=ended,
            duration_seconds=int((ended - joined).total_seconds()) if joined else 0,
        )
    result = await db.execute(
        update(InterviewSession)
        .where(InterviewSession.id == session_id, InterviewSession.status.in_(allowed))
        .values(**values)
    )
    await db.commit()
    changed = result.rowcount == 1
    if changed:
        log("state_changed", session_id, status=target, reason=reason)
    return changed


async def mark_joined(db, session_id) -> bool:
    return await _transition(db, session_id, (SessionStatus.CREATED,), SessionStatus.JOINED)


async def end_by_candidate(db, session_id) -> bool:
    allowed = (*BEFORE_END, SessionStatus.IN_PROGRESS)
    return await _transition(db, session_id, allowed, SessionStatus.ENDED_BY_CANDIDATE, "candidate")


async def fail(db, session_id, reason: str) -> bool:
    # "agent_unavailable" cannot apply once the interview is running
    allowed = BEFORE_END if reason == "agent_unavailable" else (*BEFORE_END, SessionStatus.IN_PROGRESS)
    return await _transition(db, session_id, allowed, SessionStatus.FAILED, reason)


async def start(db, session_id) -> bool:
    return await _transition(db, session_id, (SessionStatus.JOINED,), SessionStatus.IN_PROGRESS)


async def complete(db, session_id, reason: str) -> bool:
    """reason: all_questions_done or time_expired."""
    return await _transition(db, session_id, (SessionStatus.IN_PROGRESS,), SessionStatus.COMPLETED, reason)
