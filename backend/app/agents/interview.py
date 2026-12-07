"""The interview, driven by application rules. Independent of LiveKit."""

import asyncio
import contextlib
import uuid
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import update

from app.agents.unclear import MIN_CONFIDENCE, REPEAT_TEXT
from app.evaluation import service
from app.evaluation.schema import EvaluationInput
from app.persistence import turns
from app.persistence.models import (ConversationTurn, QuestionProgress, QuestionStatus, Speaker, TurnKind, TurnLatency)
from app.sessions import lifecycle
from app.sessions.rules import MAX_REPEATS, next_step
from app.telemetry.logging import log

GREETING = ("Hello, and welcome to your mock interview. I will ask you a few technical questions. "
            "Answer in your own words, and pause when you have finished.")
NUDGE_TEXT = "Take your time. Here is the question again."
CLOSING_DONE = "That was the last question. Thank you, the interview is complete."
CLOSING_TIME = "We have reached the time limit. Thank you, the interview is complete."
SILENCE_SECONDS = 20.0
RESUME_SECONDS = 8.0
MAX_MERGES = 3  # beyond this, further speech no longer cancels the evaluation


@dataclass
class Answer:
    turn_id: uuid.UUID | None
    text: str
    confidence: float | None
    speech_ended: float  # epoch seconds


@dataclass
class _Prompt:
    question: dict
    text: str
    is_followup: bool
    original_answer: str | None = None


class InterviewLoop:
    def __init__(self, factory, session_id, snapshot: dict, speaker, publish, llm, finish, *,
                 llm_provider: str = "fake", duration_seconds: float = 600,
                 silence_seconds: float = SILENCE_SECONDS, resume_seconds: float = RESUME_SECONDS):
        self.factory, self.session_id, self.snapshot = factory, session_id, snapshot
        self.speaker, self.publish, self.llm, self.finish = speaker, publish, llm, finish
        self.llm_provider = llm_provider
        self.duration_seconds = duration_seconds
        self.silence_seconds, self.resume_seconds = silence_seconds, resume_seconds
        self.questions = snapshot["questions"][: snapshot["question_count"]]
        self.current_question_id: uuid.UUID | None = None
        self.last_line = ""
        self.line_turn_id: uuid.UUID | None = None  # for usage records
        self._answers: deque[Answer | None] = deque()
        self._changed = asyncio.Event()
        self._speaking = False
        self._connected = asyncio.Event()
        self._connected.set()
        self._pending: tuple[_Prompt, list[Answer]] | None = None  # captured, not yet evaluated
        self._latency_from: Answer | None = None

    # ---- inputs from the room -------------------------------------------------

    def answer(self, answer: Answer) -> None:
        self._answers.append(answer)
        self._changed.set()

    def no_transcript(self) -> None:
        self._answers.append(None)
        self._changed.set()

    def candidate_speaking(self, speaking: bool) -> None:
        self._speaking = speaking
        self._changed.set()

    def set_connected(self, connected: bool) -> None:
        if connected:
            self._connected.set()
        else:
            self._connected.clear()
            self._speaking = False
        self._changed.set()

    # ---- the interview --------------------------------------------------------

    async def run(self) -> None:
        async with self.factory() as db:
            await lifecycle.start(db, self.session_id)  # no-op if already started
            db.add_all(QuestionProgress(session_id=self.session_id, question_id=uuid.UUID(q["id"]))
                       for q in self.questions)
            await db.commit()
        await self.publish({"type": "state", "status": "IN_PROGRESS"})

        reason, closing = "all_questions_done", CLOSING_DONE
        asking = asyncio.create_task(self._ask_all())
        try:
            done, _ = await asyncio.wait({asking}, timeout=self.duration_seconds)
            if done:
                asking.result()  # surface failures
            else:
                reason, closing = "time_expired", CLOSING_TIME
                await self._cancel(asking)
                await self._evaluate_leftover()
        finally:
            await self._cancel(asking)

        self.current_question_id = None
        await self._say(closing, TurnKind.CLOSING)
        async with self.factory() as db:
            completed = await lifecycle.complete(db, self.session_id, reason)
        if completed:
            await self.publish({"type": "state", "status": "COMPLETED", "end_reason": reason})
            await self.finish()

    async def _ask_all(self) -> None:
        await self._say(GREETING, TurnKind.GREETING)
        for index, question in enumerate(self.questions, 1):
            await self._ask(question, index)

    async def _ask(self, question: dict, index: int) -> None:
        self.current_question_id = uuid.UUID(question["id"])
        prompt = _Prompt(question, question["text"], is_followup=False)
        followups = 0
        while prompt:
            event = {"type": "question", "question_id": question["id"], "text": prompt.text,
                     "is_followup": prompt.is_followup, "index": index, "total": len(self.questions)}
            await self.publish(event)
            await self._say(prompt.text, TurnKind.FOLLOWUP if prompt.is_followup else TurnKind.QUESTION)
            if not prompt.is_followup:
                await self._progress(status=QuestionStatus.ASKED)
            prompt = await self._handle(prompt, followups)
            if prompt:
                followups += 1
                await self._progress(followups_used=followups)

    async def _handle(self, prompt: _Prompt, followups: int) -> _Prompt | None:
        """Wait for an answer to one prompt. Returns a follow-up prompt, or None to move on."""
        repeats = 0
        question_id = uuid.UUID(prompt.question["id"])
        while True:
            first = await self._next_answer(self.silence_seconds)
            if first == "silence":
                if repeats < MAX_REPEATS:
                    repeats += 1
                    await self._repeat(prompt, repeats, NUDGE_TEXT)
                    continue
                await self._give_up(prompt, "NOT_DEMONSTRATED", [], "no answer")
                return None
            parts = [first] if first else []
            if not first or self._unclear(first):
                if repeats < MAX_REPEATS:
                    repeats += 1
                    await self._repeat(prompt, repeats, REPEAT_TEXT)
                    continue
                await self._give_up(prompt, "NOT_ASSESSED", parts, "unclear")
                return None

            self._pending = (prompt, parts)
            verdict = await self._evaluate_merging(prompt, parts, followups)
            self._latency_from = parts[-1]
            ids = [p.turn_id for p in parts if p.turn_id]
            if verdict.result is None:  # failure: record it, do not score, move on
                self._pending = None
                await service.save(self.factory, self.session_id, question_id, assessment="NOT_ASSESSED",
                                   verdict=verdict, answer_turn_ids=ids, is_followup=prompt.is_followup,
                                   applied_action="next")
                await self._progress(status=QuestionStatus.ANSWERED)
                return None
            result = verdict.result
            step = next_step(result.assessment, result.proposed_action, result.follow_up_question,
                             followups, self.snapshot["max_followups_per_question"], repeats)
            if step == "repeat":
                self._pending = None
                repeats += 1
                await self._repeat(prompt, repeats, REPEAT_TEXT)
                continue
            if step == "not_assessed":
                self._pending = None
                await self._give_up(prompt, "NOT_ASSESSED", parts, "unclear")
                return None
            await service.save(self.factory, self.session_id, question_id, assessment=result.assessment,
                               verdict=verdict, answer_turn_ids=ids, is_followup=prompt.is_followup,
                               applied_action=step)
            self._pending = None
            await self._progress(status=QuestionStatus.ANSWERED)
            if step == "follow_up":
                return _Prompt(prompt.question, result.follow_up_question.strip(), True,
                               original_answer=" ".join(p.text for p in parts))
            return None

    async def _evaluate_merging(self, prompt: _Prompt, parts: list[Answer], followups: int):
        """Evaluate; if the candidate resumes speaking, cancel and evaluate the joined answer."""
        merges = 0
        while True:
            if self._speaking or self._answers:
                more = await self._next_answer(self.resume_seconds)
                if isinstance(more, Answer):
                    parts.append(more)
                    continue
            evaluation = asyncio.create_task(self._evaluate(prompt, parts, followups))
            resumed = asyncio.create_task(self._resumed())
            try:
                done, _ = await asyncio.wait({evaluation, resumed}, return_when=asyncio.FIRST_COMPLETED)
                if evaluation in done:
                    return evaluation.result()
                if merges >= MAX_MERGES:
                    return await evaluation
                merges += 1
                await self._cancel(evaluation)
            finally:
                await self._cancel(resumed)
                if not evaluation.done():
                    await self._cancel(evaluation)
            more = await self._next_answer(self.resume_seconds)
            if isinstance(more, Answer):
                parts.append(more)

    async def _evaluate(self, prompt: _Prompt, parts: list[Answer], followups: int, attempts: int = 2):
        data = EvaluationInput(
            role=self.snapshot["role"],
            experience_years=self.snapshot["experience_years"],
            question=prompt.text,
            expected_concepts=prompt.question["expected_concepts"],
            candidate_answer=" ".join(p.text for p in parts),
            followup_allowed=followups < self.snapshot["max_followups_per_question"],
            original_question=prompt.question["text"] if prompt.is_followup else None,
            original_answer=prompt.original_answer,
        )
        return await service.evaluate(self.factory, self.session_id, self.llm_provider, self.llm, data,
                                      turn_id=parts[-1].turn_id, attempts=attempts)

    async def _evaluate_leftover(self) -> None:
        """Time ran out: an answer already captured gets one attempt."""
        if not self._pending:
            return
        prompt, parts = self._pending
        self._pending = None
        verdict = await self._evaluate(prompt, parts, followups=99, attempts=1)
        result = verdict.result
        assessment = result.assessment if result and result.assessment != "UNCLEAR" else "NOT_ASSESSED"
        await service.save(self.factory, self.session_id, uuid.UUID(prompt.question["id"]),
                           assessment=assessment, verdict=verdict,
                           answer_turn_ids=[p.turn_id for p in parts if p.turn_id],
                           is_followup=prompt.is_followup, applied_action="next")

    # ---- helpers --------------------------------------------------------------

    @staticmethod
    def _unclear(answer: Answer) -> bool:
        return not answer.text.strip() or (
            answer.confidence is not None and answer.confidence < MIN_CONFIDENCE
        )

    async def _next_answer(self, timeout: float):
        """An Answer, None for speech without text, or "silence". The timer only runs while the
        candidate is connected and not speaking."""
        while True:
            self._changed.clear()
            if self._answers:
                return self._answers.popleft()
            quiet = self._connected.is_set() and not self._speaking
            try:
                await asyncio.wait_for(self._changed.wait(), timeout if quiet else None)
            except TimeoutError:
                return "silence"

    async def _resumed(self) -> None:
        while not (self._speaking or self._answers):
            self._changed.clear()
            await self._changed.wait()

    @staticmethod
    async def _cancel(task: asyncio.Task) -> None:
        if not task.done():
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    async def _say(self, text: str, kind: TurnKind) -> None:
        await self._connected.wait()
        self._answers.clear()  # only what is said after this line starts can answer it
        self.last_line = text
        # stored before speaking: a line cut off by the end of the session was still heard
        started = datetime.now(UTC)
        async with self.factory() as db:
            turn = await turns.add_turn(db, self.session_id, Speaker.INTERVIEWER, kind, text, started,
                                        started, question_id=self.current_question_id)
        self.line_turn_id = turn.id
        audio_at = await self.speaker.say(text)
        async with self.factory() as db:
            await db.execute(update(ConversationTurn).where(ConversationTurn.id == turn.id)
                             .values(ended_at=datetime.now(UTC)))
            await db.commit()
        if audio_at is None:
            await self.publish({"type": "tts_failed", "text": text})
        elif self._latency_from and self._latency_from.turn_id:
            milliseconds = max(round((audio_at - self._latency_from.speech_ended) * 1000), 0)
            async with self.factory() as db:
                db.add(TurnLatency(session_id=self.session_id, turn_id=self._latency_from.turn_id,
                                   speech_end_to_audio_ms=milliseconds))
                await db.commit()
            log("turn_latency", self.session_id, ms=milliseconds)
        self._latency_from = None

    async def _repeat(self, prompt: _Prompt, repeats: int, text: str) -> None:
        await self._progress(repeats_used=repeats)
        spoken = f"{text} {prompt.text}"
        await self.publish({"type": "repeat_request", "text": spoken})
        await self._say(spoken, TurnKind.REPEAT_REQUEST)

    async def _give_up(self, prompt: _Prompt, assessment: str, parts: list[Answer], error: str) -> None:
        await service.save(self.factory, self.session_id, uuid.UUID(prompt.question["id"]),
                           assessment=assessment, is_followup=prompt.is_followup,
                           answer_turn_ids=[p.turn_id for p in parts if p.turn_id],
                           applied_action="next", error=error)
        # a skipped follow-up does not undo an answered question
        if not prompt.is_followup:
            await self._progress(status=QuestionStatus.SKIPPED)

    async def _progress(self, **values) -> None:
        async with self.factory() as db:
            await db.execute(
                update(QuestionProgress)
                .where(QuestionProgress.session_id == self.session_id,
                       QuestionProgress.question_id == self.current_question_id)
                .values(**values)
            )
            await db.commit()
