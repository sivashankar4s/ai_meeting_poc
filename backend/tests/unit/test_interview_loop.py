import asyncio
import time

from sqlalchemy import select

from app.agents.interview import Answer, InterviewLoop
from app.ai.llm import LLMReply
from app.evaluation.schema import EvaluationResult
from app.persistence import turns
from app.persistence.models import AnswerEvaluation, InterviewSession, QuestionProgress, TurnLatency
from app.sessions import lifecycle
from tests.helpers import make_session


class Speaker:
    def __init__(self, fail=False):
        self.lines, self.fail = [], fail

    async def say(self, text):
        self.lines.append(text)
        await asyncio.sleep(0)
        return None if self.fail else time.time()


class Judge:
    model = "judge"

    def __init__(self, *kinds, delay=0.0):
        self.kinds, self.inputs, self.delay = list(kinds), [], delay

    async def evaluate(self, data):
        self.inputs.append(data)
        await asyncio.sleep(self.delay)
        kind = self.kinds.pop(0) if self.kinds else "STRONG"
        follow = kind in ("PARTIALLY_CORRECT", "INCORRECT")
        return LLMReply(EvaluationResult(
            assessment=kind, demonstrated_concepts=[], missing_concepts=[], rationale="r", confidence=0.9,
            proposed_action="FOLLOW_UP" if follow else "NEXT_QUESTION",
            follow_up_question="Tell me more?" if follow else None), "judge")


async def setup(factory, llm, speaker=None, count=2, **options):
    sid, events, finished = await make_session(factory), [], []
    async with factory() as db:
        await lifecycle.mark_joined(db, sid)
        row = await db.get(InterviewSession, sid)
        snapshot = {**row.profile_snapshot, "question_count": count}

    async def publish(event):
        events.append(event)

    async def finish():
        finished.append(True)

    options = {"silence_seconds": 0.15, "resume_seconds": 0.15, "duration_seconds": 20, **options}
    loop = InterviewLoop(factory, sid, snapshot, speaker or Speaker(), publish, llm, finish, **options)
    return loop, sid, events, finished


async def answer(loop, text="an answer", confidence=0.9):
    async with loop.factory() as db:
        at = __import__("datetime").datetime.now(__import__("datetime").UTC)
        turn = await turns.add_turn(db, loop.session_id, "CANDIDATE", "ANSWER", text, at, at,
                                    question_id=loop.current_question_id)
    loop.answer(Answer(turn.id, text, confidence, time.time()))


async def lines(loop, n):
    for _ in range(300):
        if len(loop.speaker.lines) >= n:
            return
        await asyncio.sleep(0.01)
    raise AssertionError(loop.speaker.lines)


async def rows(factory, model, sid):
    async with factory() as db:
        return list((await db.execute(select(model).where(model.session_id == sid))).scalars())


async def status(factory, sid):
    async with factory() as db:
        row = await db.get(InterviewSession, sid)
        return row.status, row.end_reason


async def test_greeting_follow_up_limit_and_completion(factory):
    llm = Judge("PARTIALLY_CORRECT", "PARTIALLY_CORRECT", "STRONG")
    loop, sid, events, finished = await setup(factory, llm, silence_seconds=5)
    task = asyncio.create_task(loop.run())
    for n in (2, 3, 4):  # greeting+q1, follow-up, q2
        await lines(loop, n)
        await answer(loop)
    await task
    spoken = loop.speaker.lines
    assert len(spoken) == 5 and spoken[2] == "Tell me more?"  # greeting, q1, follow-up, q2, closing
    assert await status(factory, sid) == ("COMPLETED", "all_questions_done") and finished
    async with factory() as db:
        kinds = [t.kind for t in await turns.list_turns(db, sid) if t.speaker == "INTERVIEWER"]
    assert kinds == ["GREETING", "QUESTION", "FOLLOWUP", "QUESTION", "CLOSING"]
    stored = await rows(factory, AnswerEvaluation, sid)
    assert [e.applied_action for e in sorted(stored, key=lambda e: e.created_at)] == ["follow_up", "next", "next"]
    assert [p.followups_used for p in await rows(factory, QuestionProgress, sid) if p.followups_used] == [1]
    assert llm.inputs[1].original_question and llm.inputs[1].followup_allowed is False
    assert [e["type"] for e in events if e["type"] == "question"] == ["question"] * 3
    assert len(await rows(factory, TurnLatency, sid)) == 3


async def test_silence_repeats_then_not_demonstrated_without_llm(factory):
    llm = Judge()
    loop, sid, _, _ = await setup(factory, llm, count=1)
    await loop.run()
    assert llm.inputs == []
    [evaluation] = await rows(factory, AnswerEvaluation, sid)
    assert evaluation.assessment == "NOT_DEMONSTRATED"
    [progress] = await rows(factory, QuestionProgress, sid)
    assert progress.status == "SKIPPED" and progress.repeats_used == 2


async def test_unclear_twice_then_not_assessed(factory):
    loop, sid, events, _ = await setup(factory, Judge(), count=1, silence_seconds=5)
    task = asyncio.create_task(loop.run())
    for n in (2, 3, 4):
        await lines(loop, n)
        await answer(loop, "mumble", confidence=0.1)
    await task
    [evaluation] = await rows(factory, AnswerEvaluation, sid)
    assert evaluation.assessment == "NOT_ASSESSED"
    assert [e["type"] for e in events].count("repeat_request") == 2


async def test_resumed_speech_cancels_and_merges(factory):
    llm = Judge("STRONG", delay=0.2)
    loop, sid, _, _ = await setup(factory, llm, count=1, silence_seconds=5, resume_seconds=2)
    task = asyncio.create_task(loop.run())
    await lines(loop, 2)
    await answer(loop, "first part")
    await asyncio.sleep(0.05)
    loop.candidate_speaking(True)
    await asyncio.sleep(0.05)
    loop.candidate_speaking(False)
    await answer(loop, "second part")
    await task
    assert llm.inputs[-1].candidate_answer == "first part second part"
    [evaluation] = await rows(factory, AnswerEvaluation, sid)
    assert len(evaluation.answer_turn_ids) == 2


async def test_time_expires_while_speaking(factory):
    loop, sid, _, finished = await setup(factory, Judge(), count=2, silence_seconds=5, duration_seconds=0.3)
    task = asyncio.create_task(loop.run())
    await lines(loop, 2)
    loop.candidate_speaking(True)
    await task
    assert await status(factory, sid) == ("COMPLETED", "time_expired") and finished
    assert sorted(p.status for p in await rows(factory, QuestionProgress, sid)) == ["ASKED", "NOT_ASKED"]


async def test_silence_timer_pauses_while_disconnected(factory):
    loop, sid, _, _ = await setup(factory, Judge(), count=1)
    task = asyncio.create_task(loop.run())
    await lines(loop, 2)
    loop.set_connected(False)
    await asyncio.sleep(0.4)
    assert len(loop.speaker.lines) == 2
    loop.set_connected(True)
    await lines(loop, 3)
    task.cancel()


async def test_failed_speech_shows_text(factory):
    loop, sid, events, _ = await setup(factory, Judge(), speaker=Speaker(fail=True), count=1)
    await loop.run()
    assert any(e["type"] == "tts_failed" and e["text"] for e in events)
    assert (await status(factory, sid))[0] == "COMPLETED"


async def test_line_cut_off_mid_speech_is_still_in_the_transcript(factory):
    class Endless(Speaker):
        async def say(self, text):
            self.lines.append(text)
            await asyncio.sleep(60)

    loop, sid, _, _ = await setup(factory, Judge(), speaker=Endless(), count=1)
    task = asyncio.create_task(loop.run())
    await lines(loop, 1)
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    async with factory() as db:
        assert [t.kind for t in await turns.list_turns(db, sid)] == ["GREETING"]


async def test_the_spoken_turn_is_known_while_speaking(factory):
    class Watching(Speaker):
        seen = []

        async def say(self, text):
            self.seen.append(self.loop.line_turn_id)
            return await super().say(text)

    speaker = Watching()
    loop, sid, _, _ = await setup(factory, Judge(), speaker=speaker, count=1)
    speaker.loop = loop
    await loop.run()
    async with factory() as db:
        interviewer = [t.id for t in await turns.list_turns(db, sid) if t.speaker == "INTERVIEWER"]
    assert speaker.seen == interviewer
