"""Next-step rules. The application decides; the model's proposal is only an input."""

from typing import Literal

MAX_REPEATS = 2
Step = Literal["follow_up", "next", "repeat", "not_assessed"]


def next_step(assessment: str, proposed_action: str, follow_up_question: str | None,
              followups_used: int, max_followups: int, repeats_used: int) -> Step:
    if assessment == "UNCLEAR":
        return "repeat" if repeats_used < MAX_REPEATS else "not_assessed"
    if (assessment != "NOT_DEMONSTRATED" and proposed_action == "FOLLOW_UP"
            and (follow_up_question or "").strip() and followups_used < max_followups):
        return "follow_up"
    return "next"
