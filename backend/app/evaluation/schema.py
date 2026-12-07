from typing import Literal

from pydantic import BaseModel


class EvaluationInput(BaseModel):
    """Everything the model sees. No conversation history (FR-029)."""

    role: str
    experience_years: int
    question: str
    expected_concepts: list[str]
    candidate_answer: str
    followup_allowed: bool
    original_question: str | None = None
    original_answer: str | None = None


class EvaluationResult(BaseModel):
    assessment: Literal["STRONG", "PARTIALLY_CORRECT", "INCORRECT", "NOT_DEMONSTRATED", "UNCLEAR"]
    demonstrated_concepts: list[str]
    missing_concepts: list[str]
    rationale: str
    confidence: float
    proposed_action: Literal["FOLLOW_UP", "NEXT_QUESTION", "REPEAT"]
    follow_up_question: str | None


def _key(text: str) -> str:
    return " ".join(text.lower().split()).rstrip(".")


def check(result: EvaluationResult, expected: list[str]) -> EvaluationResult:
    """Checks the schema cannot express. Raises ValueError when the output is unusable."""
    known = {_key(c): c for c in expected}

    def mapped(concepts: list[str]) -> list[str]:
        unknown = [c for c in concepts if _key(c) not in known]
        if unknown:
            raise ValueError("concept not in the expected list")
        return [known[_key(c)] for c in concepts]

    if not 0 <= result.confidence <= 1:
        raise ValueError("confidence outside 0..1")
    if result.proposed_action == "FOLLOW_UP" and not (result.follow_up_question or "").strip():
        raise ValueError("follow-up proposed without a question")
    return result.model_copy(update={
        "demonstrated_concepts": mapped(result.demonstrated_concepts),
        "missing_concepts": mapped(result.missing_concepts),
    })
