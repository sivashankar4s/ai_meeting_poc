import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm import create_llm
from app.api.deps import ApiError, get_db
from app.api.sessions import load
from app.evaluation import service
from app.evaluation.schema import EvaluationInput

router = APIRouter()


class EvaluationBody(BaseModel):
    question_id: uuid.UUID
    answer_text: str = Field(min_length=1, max_length=8000, pattern=r"\S")
    model: str | None = Field(default=None, max_length=64, pattern=r"^[a-z0-9.\-]+$")


@router.post("/sessions/{session_id}/evaluations", status_code=201)
async def evaluate(session_id: uuid.UUID, body: EvaluationBody, request: Request,
                   db: AsyncSession = Depends(get_db)):
    """Evaluate a typed answer, for offline testing and model comparison."""
    row = await load(db, session_id)
    snapshot = row.profile_snapshot
    question = next((q for q in snapshot["questions"] if q["id"] == str(body.question_id)), None)
    if question is None:
        raise ApiError(404, "question_not_found", "That question is not part of this session.")
    settings, factory = request.app.state.settings, request.app.state.session_factory
    data = EvaluationInput(
        role=snapshot["role"], experience_years=snapshot["experience_years"],
        question=question["text"], expected_concepts=question["expected_concepts"],
        candidate_answer=body.answer_text,
        followup_allowed=snapshot["max_followups_per_question"] > 0,
    )
    verdict = await service.evaluate(factory, row.id, settings.llm_provider,
                                     create_llm(settings, body.model), data)
    assessment = verdict.result.assessment if verdict.result else "NOT_ASSESSED"
    error = None
    if assessment == "UNCLEAR":  # never stored as a score
        assessment, error = "NOT_ASSESSED", "unclear"
    saved = await service.save(factory, row.id, body.question_id, assessment=assessment,
                               verdict=verdict, error=error)
    return {
        "id": saved.id, "assessment": saved.assessment,
        "demonstrated_concepts": saved.demonstrated_concepts,
        "missing_concepts": saved.missing_concepts, "rationale": saved.rationale,
        "confidence": saved.confidence, "proposed_action": saved.proposed_action,
        "follow_up_question": saved.follow_up_question, "model": saved.model, "error": saved.error,
    }
