"""Checks stored interviews: completion, follow-up limit, question count and response delay.

Usage: uv run python -m app.evaluation.run_check [candidate_ref_prefix] [--last N]
"""

import argparse
import asyncio
import math

from sqlalchemy import select

from app.config.settings import get_settings
from app.persistence.db import make_engine, make_session_factory
from app.persistence.models import InterviewSession, QuestionProgress, TurnLatency

TARGET_MS = 5000


def percentile(values: list[int], share: float) -> int:
    """Nearest-rank percentile."""
    return sorted(values)[max(math.ceil(share * len(values)) - 1, 0)]


async def main(prefix: str, last: int) -> None:
    engine = make_engine(get_settings().database_url)
    async with make_session_factory(engine)() as db:
        sessions = list((await db.execute(
            select(InterviewSession)
            .where(InterviewSession.candidate_ref.startswith(prefix, autoescape=True),
                   InterviewSession.started_at.is_not(None))
            .order_by(InterviewSession.created_at.desc()).limit(last)
        )).scalars())
        ids = [s.id for s in sessions]
        progress = list((await db.execute(
            select(QuestionProgress).where(QuestionProgress.session_id.in_(ids)))).scalars())
        delays = list((await db.execute(
            select(TurnLatency.speech_end_to_audio_ms).where(TurnLatency.session_id.in_(ids)))).scalars())
    await engine.dispose()

    violations = 0
    for session in sessions:
        rows = [p for p in progress if p.session_id == session.id]
        limit = session.profile_snapshot["max_followups_per_question"]
        violations += sum(p.followups_used > limit for p in rows)
        violations += len(rows) > session.profile_snapshot["question_count"]
    completed = sum(s.end_reason == "all_questions_done" for s in sessions)
    print(f"Interviews: {len(sessions)}, completed all questions: {completed}")
    print(f"Limit violations (follow-ups or question count): {violations}")
    if delays:
        within = sum(d <= TARGET_MS for d in delays) / len(delays)
        print(f"Response delay p90: {percentile(delays, 0.9)} ms over {len(delays)} turns; "
              f"{within:.0%} within {TARGET_MS} ms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("prefix", nargs="?", default="")
    parser.add_argument("--last", type=int, default=10)
    args = parser.parse_args()
    asyncio.run(main(args.prefix, args.last))
