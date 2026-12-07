import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.models import InterviewSession, RoleProfile
from app.telemetry.logging import log


def snapshot(profile: RoleProfile) -> dict:
    return {
        "role": profile.role,
        "experience_years": profile.experience_years,
        "topics": profile.topics,
        "duration_minutes": profile.duration_minutes,
        "question_count": profile.question_count,
        "max_followups_per_question": profile.max_followups_per_question,
        "questions": [
            {"id": str(q.id), "position": q.position, "topic": q.topic, "text": q.text,
             "expected_concepts": q.expected_concepts}
            for q in profile.questions
        ],
    }


async def create_session(db: AsyncSession, profile_id: uuid.UUID, candidate_ref: str):
    profile = await db.get(RoleProfile, profile_id)
    if profile is None:
        return None
    session_id = uuid.uuid4()
    row = InterviewSession(
        id=session_id,
        candidate_ref=candidate_ref,
        profile_id=profile.id,
        profile_snapshot=snapshot(profile),
        room_name=f"interview-{session_id.hex}",
    )
    db.add(row)
    await db.commit()
    log("session_created", row.id)
    return row
