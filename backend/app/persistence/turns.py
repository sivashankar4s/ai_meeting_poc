import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.models import ConversationTurn, InterviewSession
from app.telemetry.logging import log


async def add_turn(db: AsyncSession, session_id: uuid.UUID, speaker: str, kind: str, text: str,
                   started_at: datetime, ended_at: datetime, confidence: float | None = None,
                   question_id: uuid.UUID | None = None) -> ConversationTurn | None:
    """Store a turn with the next sequence number. Blank text stores nothing."""
    text = text.strip()
    if not text:
        return None
    # lock the session row so concurrent writers cannot take the same number
    await db.execute(
        select(InterviewSession.id).where(InterviewSession.id == session_id).with_for_update()
    )
    last = await db.scalar(
        select(func.max(ConversationTurn.sequence)).where(ConversationTurn.session_id == session_id)
    )
    turn = ConversationTurn(
        session_id=session_id, sequence=(last or 0) + 1, speaker=speaker, kind=kind, text=text,
        started_at=started_at, ended_at=ended_at, stt_confidence=confidence, question_id=question_id,
    )
    db.add(turn)
    await db.commit()
    log("turn_stored", session_id, turn_id=turn.id, sequence=turn.sequence, kind=kind)
    return turn


async def list_turns(db: AsyncSession, session_id: uuid.UUID) -> list[ConversationTurn]:
    result = await db.execute(
        select(ConversationTurn)
        .where(ConversationTurn.session_id == session_id)
        .order_by(ConversationTurn.sequence)
    )
    return list(result.scalars())
