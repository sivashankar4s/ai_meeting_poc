import array

import pytest

from app.agents.audio import clip_frames, is_speech
from app.seed import validate_profile


def test_profile_needs_enough_questions():
    with pytest.raises(ValueError):
        validate_profile({"question_count": 2, "duration_minutes": 1, "max_followups_per_question": 1,
                          "questions": [{"expected_concepts": ["a"]}]})
    with pytest.raises(ValueError):
        validate_profile({"question_count": 1, "duration_minutes": 1, "max_followups_per_question": 1,
                          "questions": [{"expected_concepts": []}]})


def test_greeting_clip_loads():
    frames = list(clip_frames())
    assert frames and frames[0].sample_rate == 48000 and frames[0].num_channels == 1


def test_speech_level():
    assert not is_speech(array.array("h", [10] * 160).tobytes())
    assert is_speech(array.array("h", [6000, -6000] * 80).tobytes())


async def test_reseeding_updates_changed_questions(factory, tmp_path, monkeypatch):
    from sqlalchemy import select

    from app import seed as seeding
    from app.persistence.models import Question

    changed = (seeding.PROFILES / "senior_java.yaml").read_text(encoding="utf-8").replace("PLACEHOLDER: ", "")
    (tmp_path / "senior_java.yaml").write_text(changed, encoding="utf-8")
    monkeypatch.setattr(seeding, "PROFILES", tmp_path)
    async with factory() as db:
        await seeding.seed(db)
    async with factory() as db:
        texts = (await db.execute(select(Question.text))).scalars().all()
    assert len(texts) == 5 and not any("PLACEHOLDER" in t for t in texts)
