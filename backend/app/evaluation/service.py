import asyncio
import time
import uuid
from dataclasses import dataclass

from app.ai.llm import LLMReply
from app.evaluation.schema import EvaluationInput, EvaluationResult, check
from app.persistence.models import AnswerEvaluation, Capability, Outcome
from app.telemetry import usage
from app.telemetry.logging import log


@dataclass
class Verdict:
    result: EvaluationResult | None
    model: str
    error: str | None = None


async def _record(factory, session_id, provider, reply: LLMReply, started: float, attempt: int,
                  turn_id) -> None:
    async with factory() as db:
        await usage.record(
            db, session_id, Capability.LLM, provider, reply.model, turn_id=turn_id,
            input_tokens=reply.input_tokens, output_tokens=reply.output_tokens,
            cache_read_tokens=reply.cache_read_tokens,
            latency_ms=round((time.monotonic() - started) * 1000),
            outcome=Outcome(reply.outcome), attempt=attempt,
        )


async def evaluate(factory, session_id: uuid.UUID, provider: str, llm, data: EvaluationInput, *,
                   turn_id: uuid.UUID | None = None, attempts: int = 2) -> Verdict:
    """Ask the model, validate, retry once. Every attempt is recorded, including cancelled ones."""
    error = "no attempt"
    model = llm.model
    for attempt in range(1, attempts + 1):
        started = time.monotonic()
        try:
            reply = await llm.evaluate(data)
        except asyncio.CancelledError:
            cancelled = LLMReply(None, llm.model, outcome="ERROR")
            await _record(factory, session_id, provider, cancelled, started, attempt, turn_id)
            raise
        model = reply.model
        result = None
        if reply.result is None:
            error = reply.outcome.lower()
        else:
            try:
                result = check(reply.result, data.expected_concepts)
            except ValueError as exc:
                error, reply.outcome = f"invalid output: {exc}", "ERROR"
        await _record(factory, session_id, provider, reply, started, attempt, turn_id)
        if result:
            return Verdict(result, model)
        log("evaluation_failed", session_id, attempt=attempt, error=error)
    return Verdict(None, model, error)


async def save(factory, session_id: uuid.UUID, question_id: uuid.UUID, *, assessment: str,
               verdict: Verdict | None = None, answer_turn_ids: list[uuid.UUID] | None = None,
               is_followup: bool = False, applied_action: str | None = None,
               error: str | None = None) -> AnswerEvaluation:
    result = verdict.result if verdict else None
    row = AnswerEvaluation(
        session_id=session_id,
        question_id=question_id,
        answer_turn_ids=[str(t) for t in answer_turn_ids or []],
        is_followup=is_followup,
        assessment=assessment,
        demonstrated_concepts=result.demonstrated_concepts if result else [],
        missing_concepts=result.missing_concepts if result else [],
        rationale=result.rationale if result else None,
        confidence=result.confidence if result else None,
        proposed_action=result.proposed_action if result else None,
        applied_action=applied_action,
        follow_up_question=result.follow_up_question if result else None,
        model=verdict.model if verdict else None,
        error=error or (verdict.error if verdict else None),
    )
    async with factory() as db:
        db.add(row)
        await db.commit()
    log("evaluation_stored", session_id, assessment=assessment, action=applied_action)
    return row
