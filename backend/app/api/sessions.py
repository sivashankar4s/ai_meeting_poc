import uuid
from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import ApiError, get_db
from app.persistence.models import (FINAL_STATES, ConversationTurn, InterviewSession, SessionStatus,
                                    TurnKind, now)
from app.sessions import lifecycle, service
from app.telemetry.logging import log

router = APIRouter()


class CreateBody(BaseModel):
    profile_id: uuid.UUID
    candidate_ref: str = Field(min_length=1, max_length=64)


class JoinBody(BaseModel):
    consent_ai_processing: bool = False


class EndBody(BaseModel):
    reason: Literal["candidate", "agent_unavailable"]


async def load(db: AsyncSession, session_id: uuid.UUID) -> InterviewSession:
    row = await db.get(InterviewSession, session_id, populate_existing=True)
    if row is None:
        raise ApiError(404, "session_not_found", "Session not found.")
    return row


async def view_with_question(db: AsyncSession, row: InterviewSession) -> dict:
    body = view(row)
    if row.status == SessionStatus.IN_PROGRESS:
        turn = await db.scalar(
            select(ConversationTurn)
            .where(ConversationTurn.session_id == row.id,
                   ConversationTurn.kind.in_((TurnKind.QUESTION, TurnKind.FOLLOWUP)))
            .order_by(ConversationTurn.sequence.desc())
            .limit(1)
        )
        if turn:  # text only: expected concepts never reach the browser
            body["current_question"] = {"question_id": turn.question_id, "text": turn.text}
    return body


def view(row: InterviewSession) -> dict:
    return {"id": row.id, "status": row.status, "end_reason": row.end_reason,
            "started_at": row.started_at, "ended_at": row.ended_at, "current_question": None}


@router.post("/sessions", status_code=201)
async def create(body: CreateBody, db: AsyncSession = Depends(get_db)):
    row = await service.create_session(db, body.profile_id, body.candidate_ref)
    if row is None:
        raise ApiError(404, "profile_not_found", "Profile not found.")
    return {"id": row.id, "status": row.status, "room_name": row.room_name}


@router.post("/sessions/{session_id}/join")
async def join(session_id: uuid.UUID, body: JoinBody, request: Request,
               db: AsyncSession = Depends(get_db)):
    row = await load(db, session_id)
    if row.status in FINAL_STATES:
        raise ApiError(409, "session_ended", "This interview has already ended.")
    if not body.consent_ai_processing:
        raise ApiError(400, "consent_required", "Consent to AI processing is required to join.")
    gateway = request.app.state.gateway
    try:
        await gateway.ensure_room(row.room_name)
    except Exception as exc:
        log("media_error", row.id, error=type(exc).__name__)
        raise ApiError(503, "media_unavailable", "The interview room is not available.") from exc
    row.consent_ai_at = row.consent_ai_at or now()
    await db.commit()
    token, expires_at = gateway.create_token(row.id, row.room_name)
    log("join_token_issued", row.id)
    return {"livekit_url": gateway.url, "token": token, "room_name": row.room_name,
            "expires_at": expires_at}


@router.get("/sessions/{session_id}")
async def status(session_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    return await view_with_question(db, await load(db, session_id))


@router.post("/sessions/{session_id}/start")
async def start(session_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    row = await load(db, session_id)
    if not await lifecycle.start(db, row.id):
        raise ApiError(409, "invalid_state", "The interview can only start after joining.")
    return view(await load(db, session_id))


@router.post("/sessions/{session_id}/end")
async def end(session_id: uuid.UUID, body: EndBody, request: Request,
              db: AsyncSession = Depends(get_db)):
    row = await load(db, session_id)
    if body.reason == "candidate":
        changed = await lifecycle.end_by_candidate(db, row.id)
    else:
        changed = await lifecycle.fail(db, row.id, "agent_unavailable")
    if changed:
        try:
            await request.app.state.gateway.delete_room(row.room_name)
        except Exception as exc:  # the room may never have existed
            log("room_delete_failed", row.id, error=type(exc).__name__)
    return view(await load(db, session_id))
