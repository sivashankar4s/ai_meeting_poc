import asyncio
from pathlib import Path

import yaml
from sqlalchemy import delete, select

from app.persistence.models import Question, RoleProfile

PROFILES = Path(__file__).parent / "config" / "profiles"


def validate_profile(data: dict) -> None:
    questions = data["questions"]
    if data["duration_minutes"] <= 0 or data["question_count"] <= 0:
        raise ValueError("duration_minutes and question_count must be positive")
    if data["max_followups_per_question"] < 0:
        raise ValueError("max_followups_per_question cannot be negative")
    if len(questions) < data["question_count"]:
        raise ValueError("profile has fewer questions than question_count")
    if any(not q["expected_concepts"] for q in questions):
        raise ValueError("every question needs at least one expected concept")


async def seed(db) -> None:
    """Idempotent. An existing profile (by name) is updated from its file; earlier sessions are
    unaffected because they keep their own snapshot."""
    for path in sorted(PROFILES.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        validate_profile(data)
        questions = data.pop("questions")
        profile = await db.scalar(select(RoleProfile).where(RoleProfile.name == data["name"]))
        if profile is None:
            db.add(RoleProfile(
                **data, questions=[Question(position=i, **q) for i, q in enumerate(questions, 1)]
            ))
            continue
        for key, value in data.items():
            setattr(profile, key, value)
        current = [{"topic": q.topic, "text": q.text, "expected_concepts": q.expected_concepts}
                   for q in profile.questions]
        if current != questions:
            await db.execute(delete(Question).where(Question.profile_id == profile.id))
            db.add_all(Question(profile_id=profile.id, position=i, **q) for i, q in enumerate(questions, 1))
    await db.commit()


async def main() -> None:
    from app.config.settings import get_settings
    from app.persistence.db import make_engine, make_session_factory

    engine = make_engine(get_settings().database_url)
    async with make_session_factory(engine)() as db:
        await seed(db)
    await engine.dispose()
    print("Seeded.")


if __name__ == "__main__":
    asyncio.run(main())
