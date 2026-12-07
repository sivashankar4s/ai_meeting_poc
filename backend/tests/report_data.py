import uuid
from datetime import UTC, datetime

from app.evaluation import service
from app.evaluation.schema import EvaluationResult
from app.persistence import turns
from app.persistence.models import (Capability, InterviewSession, Outcome, QuestionProgress, TurnLatency)
from app.sessions import lifecycle
from app.telemetry import usage
from tests.helpers import make_session


async def seeded(factory, end="complete", asked=True):
    """A session with two answered questions (one with a follow-up and a merged answer)."""
    sid = await make_session(factory)
    now = datetime.now(UTC)
    async with factory() as db:
        await lifecycle.mark_joined(db, sid)
        await lifecycle.start(db, sid)
        questions = (await db.get(InterviewSession, sid)).profile_snapshot["questions"]
    if asked:
        q1, q2 = (uuid.UUID(q["id"]) for q in questions[:2])
        async with factory() as db:
            db.add_all(QuestionProgress(session_id=sid, question_id=uuid.UUID(q["id"])) for q in questions)
            await db.commit()
            async def add(speaker, kind, text, question):
                return await turns.add_turn(db, sid, speaker, kind, text, now, now, question_id=question)
            await add("INTERVIEWER", "GREETING", "Hello", None)
            await add("INTERVIEWER", "QUESTION", questions[0]["text"], q1)
            first = await add("CANDIDATE", "ANSWER", "part one", q1)
            second = await add("CANDIDATE", "ANSWER", "part two", q1)
            await add("INTERVIEWER", "FOLLOWUP", "How so?", q1)
            third = await add("CANDIDATE", "ANSWER", "like this", q1)
            await add("INTERVIEWER", "QUESTION", questions[1]["text"], q2)
            for question, status, used in ((q1, "ANSWERED", 1), (q2, "SKIPPED", 0)):
                row = await db.get(QuestionProgress, (sid, question))
                row.status, row.followups_used = status, used
            db.add_all(TurnLatency(session_id=sid, turn_id=third.id, speech_end_to_audio_ms=ms)
                       for ms in (800, 900, 1000, 1100, 1200, 1300, 1400, 1500, 1600, 6000))
            await db.commit()
        result = EvaluationResult(assessment="PARTIALLY_CORRECT", demonstrated_concepts=["a"],
                                  missing_concepts=["b"], rationale="because", confidence=0.7,
                                  proposed_action="FOLLOW_UP", follow_up_question="How so?")
        await service.save(factory, sid, q1, assessment="PARTIALLY_CORRECT", applied_action="follow_up",
                           verdict=service.Verdict(result, "claude-opus-5-5"),
                           answer_turn_ids=[first.id, second.id])
        await service.save(factory, sid, q1, assessment="STRONG", is_followup=True, applied_action="next",
                           verdict=service.Verdict(result, "claude-opus-5-5"), answer_turn_ids=[third.id])
        await service.save(factory, sid, q2, assessment="NOT_ASSESSED", applied_action="next", error="timeout")
        async with factory() as db:
            await usage.record(db, sid, Capability.LLM, "anthropic", "claude-opus-5-5",
                               input_tokens=1000, output_tokens=500, latency_ms=2000)
            await usage.record(db, sid, Capability.LLM, "anthropic", "claude-opus-5-5",
                               latency_ms=8000, outcome=Outcome.TIMEOUT, attempt=2)
            await usage.record(db, sid, Capability.STT, "deepgram", "nova-3", audio_seconds=60, latency_ms=400)
            await usage.record(db, sid, Capability.TTS, "deepgram", "aura-2-andromeda-en",
                               characters=1000, latency_ms=200)
    async with factory() as db:
        if end == "complete":
            await lifecycle.complete(db, sid, "all_questions_done")
        elif end == "candidate":
            await lifecycle.end_by_candidate(db, sid)
        elif end == "fail":
            await lifecycle.fail(db, sid, "stt_failed")
    return sid
