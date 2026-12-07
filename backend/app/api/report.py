import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import ApiError, get_db
from app.api.sessions import load
from app.persistence.models import FINAL_STATES
from app.sessions.report import build_report

router = APIRouter()


@router.get("/sessions/{session_id}/report")
async def report(session_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    row = await load(db, session_id)
    if row.status not in FINAL_STATES:
        raise ApiError(409, "session_not_final", "The report is available once the interview has ended.")
    return await build_report(db, row.id)
