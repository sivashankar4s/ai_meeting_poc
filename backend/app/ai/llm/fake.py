"""Stand-in evaluator with predictable results. It does not judge knowledge."""

import re

from app.ai.llm import LLMReply
from app.evaluation.schema import EvaluationInput, EvaluationResult


class FakeLLM:
    model = "fake-llm"

    def __init__(self, mode: str = ""):
        self.mode = mode  # "timeout" or "invalid" to exercise failures

    async def evaluate(self, data: EvaluationInput) -> LLMReply:
        if self.mode == "timeout":
            return LLMReply(None, self.model, outcome="TIMEOUT")
        if self.mode == "invalid":
            return LLMReply(None, self.model, outcome="ERROR")
        words = set(re.findall(r"[a-z]{4,}", data.candidate_answer.lower()))
        shown = [c for c in data.expected_concepts if words & set(re.findall(r"[a-z]{4,}", c.lower()))]
        utterance = re.search(r"test utterance (\d+)", data.candidate_answer)
        if utterance:  # alternate so the stand-in exercises follow-ups
            kind = "PARTIALLY_CORRECT" if int(utterance[1]) % 2 else "STRONG"
        elif len(shown) == len(data.expected_concepts):
            kind = "STRONG"
        else:
            kind = "PARTIALLY_CORRECT" if shown else "INCORRECT"
        follow = data.followup_allowed and kind != "STRONG"
        return LLMReply(EvaluationResult(
            assessment=kind,
            demonstrated_concepts=shown,
            missing_concepts=[c for c in data.expected_concepts if c not in shown],
            rationale="Stand-in evaluator result.",
            confidence=0.5,
            proposed_action="FOLLOW_UP" if follow else "NEXT_QUESTION",
            follow_up_question="Can you give a practical example?" if follow else None,
        ), self.model, input_tokens=0, output_tokens=0)
