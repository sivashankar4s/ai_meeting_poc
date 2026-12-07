"""Assembles the interview report from stored data. Read only."""

import uuid

from sqlalchemy import select

from app.evaluation.run_check import percentile
from app.persistence import turns
from app.persistence.models import (AnswerEvaluation, InterviewSession, Outcome, ProviderUsage,
                                    QuestionProgress, TurnKind, TurnLatency)
from app.telemetry.pricing import load_prices

NOTICE = "AI-generated assessment; not for hiring decisions."
UNITS = {
    "STT": ("audio_seconds",),
    "LLM": ("input_tokens", "output_tokens", "cache_read_tokens"),
    "TTS": ("characters", "audio_seconds"),
}


async def _all(db, model, session_id, order=None):
    query = select(model).where(model.session_id == session_id)
    if order is not None:
        query = query.order_by(order)
    return list((await db.execute(query)).scalars())


def _evaluation(row: AnswerEvaluation) -> dict:
    return {
        "id": row.id, "is_followup": row.is_followup,
        # typed evaluations made through the API were never part of the conversation
        "source": "interview" if row.applied_action else "typed",
        "assessment": row.assessment, "demonstrated_concepts": row.demonstrated_concepts,
        "missing_concepts": row.missing_concepts, "rationale": row.rationale,
        "confidence": row.confidence, "proposed_action": row.proposed_action,
        "applied_action": row.applied_action, "follow_up_question": row.follow_up_question,
        "answer_turn_ids": row.answer_turn_ids, "model": row.model, "error": row.error,
    }


def _usage(rows: list[ProviderUsage]) -> dict:
    by_capability = {}
    for capability, units in UNITS.items():
        mine = [r for r in rows if r.capability == capability]
        known = [r.estimated_cost_usd for r in mine if r.estimated_cost_usd is not None]
        delays = [r.latency_ms for r in mine if r.latency_ms is not None]
        by_capability[capability] = {
            "calls": len(mine),
            "unknown_cost_calls": len(mine) - len(known),
            "units": {u: round(sum(getattr(r, u) or 0 for r in mine), 3) for u in units},
            "avg_latency_ms": round(sum(delays) / len(delays)) if delays else None,
            # with calls but no known price, the cost is unknown rather than zero
            "cost_usd": float(sum(known)) if known or not mine else None,
        }
    known = [r.estimated_cost_usd for r in rows if r.estimated_cost_usd is not None]
    dates = [r.price_as_of for r in rows if r.price_as_of]
    return {
        "by_capability": by_capability,
        "total_cost_usd": float(sum(known)) if known or not rows else None,
        "cost_complete": len(known) == len(rows),
        "pricing_as_of": max(dates).isoformat() if dates else None,
    }


def _assumptions(rows: list[ProviderUsage]) -> list[str]:
    notes = [
        "Costs are estimates from the configured price list, not vendor invoices.",
        "Self-hosted media server, database and compute costs are not included.",
        "Speech-to-text is billed for nearly the whole interview: silence is sent while the "
        "interviewer speaks.",
        "A cancelled or failed call that reported no usage has unknown cost.",
    ]
    stand_ins = {p["provider"] for p in load_prices() if p.get("stand_in")}
    if any(r.provider in stand_ins for r in rows):
        notes.append("Stand-in providers were used: their usage and zero cost are not real.")
    if any(r.provider == "deepgram" and r.capability == "STT" for r in rows):
        notes.append("The Deepgram speech-to-text rate is promotional with no stated end date.")
    return notes


async def build_report(db, session_id: uuid.UUID) -> dict | None:
    session = await db.get(InterviewSession, session_id, populate_existing=True)
    if session is None:
        return None
    snapshot = session.profile_snapshot
    transcript = await turns.list_turns(db, session_id)
    evaluations = await _all(db, AnswerEvaluation, session_id, AnswerEvaluation.created_at)
    progress = {p.question_id: p for p in await _all(db, QuestionProgress, session_id)}
    usage_rows = await _all(db, ProviderUsage, session_id, ProviderUsage.created_at)
    delays = [t.speech_end_to_audio_ms for t in await _all(db, TurnLatency, session_id)]

    questions = []
    for question in snapshot["questions"][: snapshot["question_count"]]:
        qid = uuid.UUID(question["id"])
        mine = [t for t in transcript if t.question_id == qid]
        state = progress.get(qid)
        questions.append({
            "question_id": qid, "question": question["text"], "topic": question["topic"],
            "status": state.status if state else "NOT_ASKED",
            "answers": [{"turn_id": t.id, "text": t.text} for t in mine if t.kind == TurnKind.ANSWER],
            "followups": [{"turn_id": t.id, "text": t.text} for t in mine if t.kind == TurnKind.FOLLOWUP],
            "evaluations": [_evaluation(e) for e in evaluations if e.question_id == qid],
        })

    failures = [
        {"capability": r.capability, "provider": r.provider, "model": r.model, "outcome": r.outcome,
         "attempt": r.attempt, "at": r.created_at}
        for r in usage_rows if r.outcome != Outcome.OK
    ]
    return {
        "session": {
            "id": session.id, "candidate_ref": session.candidate_ref, "status": session.status,
            "end_reason": session.end_reason, "duration_seconds": session.duration_seconds,
            "role": snapshot["role"],
        },
        "profile": {k: snapshot[k] for k in ("role", "experience_years", "topics")},
        "questions": questions,
        "transcript": [
            {"id": t.id, "sequence": t.sequence, "speaker": t.speaker, "kind": t.kind, "text": t.text,
             "started_at": t.started_at, "ended_at": t.ended_at}
            for t in transcript
        ],
        "usage": _usage(usage_rows),
        "latency": {"turns": len(delays), "p90_ms": percentile(delays, 0.9) if delays else None},
        "failures": failures,
        "assumptions": _assumptions(usage_rows),
        "notice": NOTICE,
    }
