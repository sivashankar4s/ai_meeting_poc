from typing import Literal

MAX_REPEATS = 2
MIN_CONFIDENCE = 0.5  # to be tuned with real speech
REPEAT_TEXT = "Sorry, I didn't catch that. Could you repeat it?"


class RepeatTracker:
    """Decides what to do with a transcript. Nothing here ever scores the candidate."""

    def __init__(self) -> None:
        self.repeats = 0

    def assess(self, text: str, confidence: float | None) -> Literal["accept", "repeat", "move_on"]:
        if text.strip() and (confidence is None or confidence >= MIN_CONFIDENCE):
            self.repeats = 0
            return "accept"
        if self.repeats < MAX_REPEATS:
            self.repeats += 1
            return "repeat"
        self.repeats = 0
        return "move_on"
