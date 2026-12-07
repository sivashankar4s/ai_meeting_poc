import uuid

from fastapi import APIRouter, Depends
from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import ApiError, get_db
from app.api.sessions import load
from app.persistence import turns
from app.persistence.models import FINAL_STATES, Speaker, TurnKind

router = APIRouter()


class TurnBody(BaseModel):
    speaker: Speaker
    kind: TurnKind
    text: str = Field(min_length=1, pattern=r"\S")
    question_id: uuid.UUID | None = None
    started_at: AwareDatetime
    ended_at: AwareDatetime


@router.post("/sessions/{session_id}/turns", status_code=201)
async def save_turn(session_id: uuid.UUID, body: TurnBody, db: AsyncSession = Depends(get_db)):
    row = await load(db, session_id)
    if row.status in FINAL_STATES:
        raise ApiError(409, "session_ended", "This interview has already ended.")
    turn = await turns.add_turn(db, row.id, body.speaker, body.kind, body.text,
                                body.started_at, body.ended_at, question_id=body.question_id)
    return {"id": turn.id, "sequence": turn.sequence}
