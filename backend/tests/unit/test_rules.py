import pytest

from app.sessions.rules import next_step


def step(assessment="PARTIALLY_CORRECT", action="FOLLOW_UP", text="Why?", used=0, limit=1, repeats=0):
    return next_step(assessment, action, text, used, limit, repeats)


@pytest.mark.parametrize("assessment", ["STRONG", "PARTIALLY_CORRECT", "INCORRECT"])
def test_one_follow_up_allowed(assessment):
    assert step(assessment) == "follow_up"


def test_follow_up_rejected():
    assert step(used=1) == "next"
    assert step(limit=0) == "next"
    assert step(text=None) == "next"
    assert step(text="  ") == "next"
    assert step(action="NEXT_QUESTION") == "next"


def test_no_follow_up_when_nothing_was_demonstrated():
    assert step("NOT_DEMONSTRATED") == "next"


def test_unclear_repeats_then_gives_up_without_scoring():
    assert step("UNCLEAR", repeats=0) == "repeat"
    assert step("UNCLEAR", repeats=1) == "repeat"
    assert step("UNCLEAR", repeats=2) == "not_assessed"
