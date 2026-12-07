import asyncio
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

from livekit.agents import (Agent, AgentSession, APIConnectOptions, JobContext, StopResponse,
                            inference, room_io)
from livekit.agents.voice.agent_session import SessionConnectOptions

from app.agents.interview import Answer
from app.agents.unclear import REPEAT_TEXT, RepeatTracker
from app.persistence import turns
from app.persistence.models import Capability, Outcome, Speaker, TurnKind
from app.telemetry import usage
from app.telemetry.logging import log

STT_MAX_RETRIES = 2
TTS_MAX_RETRIES = 2
ENDPOINTING = {"min_delay": 0.8, "max_delay": 3.0}  # to be tuned with real speech


def _utc(epoch: float) -> datetime:
    return datetime.fromtimestamp(epoch, UTC)


class TranscriptRecorder:
    """Stores turns and usage in the order events arrive. Independent of LiveKit."""

    def __init__(self, factory, session_id, publish: Callable[[dict], Awaitable[None]],
                 provider: str, model: str):
        self.factory, self.session_id, self.publish = factory, session_id, publish
        self.provider, self.model = provider, model
        self.tracker = RepeatTracker()
        self.interview = None  # when set, the interview decides about repeats
        self._lock = asyncio.Lock()
        self._failed_attempts: dict[tuple, int] = {}

    async def on_turn(self, text: str, confidence: float | None, started: float, ended: float,
                      delay: float | None) -> None:
        async with self._lock:
            question_id = self.interview.current_question_id if self.interview else None
            async with self.factory() as db:
                turn = await turns.add_turn(db, self.session_id, Speaker.CANDIDATE, TurnKind.ANSWER,
                                            text, _utc(started), _utc(ended), confidence,
                                            question_id=question_id)
                if turn:
                    latency = None if delay is None else round(delay * 1000)
                    await usage.link_turn(db, self.session_id, Capability.STT, turn.id, latency)
            if self.interview:
                self.interview.answer(Answer(turn.id if turn else None, text, confidence, ended))
            elif self.tracker.assess(text, confidence) == "repeat":
                await self._ask_to_repeat()

    async def on_no_transcript(self) -> None:
        async with self._lock:
            if self.interview:
                self.interview.no_transcript()
            elif self.tracker.assess("", None) == "repeat":
                await self._ask_to_repeat()

    async def _ask_to_repeat(self) -> None:
        at = _utc(time.time())
        async with self.factory() as db:
            await turns.add_turn(db, self.session_id, Speaker.INTERVIEWER, TurnKind.REPEAT_REQUEST,
                                 REPEAT_TEXT, at, at)
        await self.publish({"type": "repeat_request", "text": REPEAT_TEXT})

    async def on_usage(self, audio_seconds: float) -> None:
        async with self._lock, self.factory() as db:
            self._failed_attempts.pop((Capability.STT, None), None)
            await usage.record(db, self.session_id, Capability.STT, self.provider, self.model,
                               audio_seconds=audio_seconds)

    async def on_failure(self) -> None:
        """Speech-to-text gave up. The failed attempts are already recorded."""
        await self.publish({"type": "error", "code": "stt_failed"})

    async def on_provider_error(self, capability: str, provider: str, model: str,
                                turn_id=None) -> None:
        """One row per failed attempt, retries included."""
        async with self._lock, self.factory() as db:
            key = (capability, turn_id)  # each spoken line has its own attempts
            attempt = self._failed_attempts.get(key, 0) + 1
            self._failed_attempts[key] = attempt
            await usage.record(db, self.session_id, Capability(capability), provider, model,
                               turn_id=turn_id, outcome=Outcome.ERROR, attempt=attempt)

    async def on_speech(self, provider: str, model: str, metrics, turn_id=None) -> None:
        async with self._lock, self.factory() as db:
            self._failed_attempts.pop((Capability.TTS, turn_id), None)
            await usage.record(db, self.session_id, Capability.TTS, provider, model,
                               turn_id=turn_id, characters=metrics.characters_count,
                               audio_seconds=metrics.audio_duration,
                               latency_ms=round(max(metrics.ttfb, 0) * 1000))

    async def drain(self) -> None:
        async with self._lock:
            pass


class _Listener(Agent):
    def __init__(self, on_message):
        super().__init__(instructions="")
        self._on_message = on_message

    async def on_user_turn_completed(self, turn_ctx, new_message) -> None:
        self._on_message(new_message)
        raise StopResponse()  # the application, not a model, decides what happens next


class Voice:
    """Speaks application-chosen text and reports when the audio started."""

    def __init__(self, session: AgentSession):
        self._session = session
        self._started: float | None = None
        self.failed = False
        session.on("agent_state_changed", self._on_state)

    def _on_state(self, event) -> None:
        if event.new_state == "speaking" and self._started is None:
            self._started = time.time()

    async def say(self, text: str) -> float | None:
        """Epoch time the audio started, or None if it could not be spoken."""
        self._started, self.failed = None, False
        await self._session.say(text, allow_interruptions=False, add_to_chat_ctx=False)
        return None if self.failed else self._started or time.time()


class VoicePipeline:
    """VAD, turn detection, speech-to-text and text-to-speech in one LiveKit session."""

    def __init__(self, ctx: JobContext, recorder: TranscriptRecorder, stt, tts, vad, *,
                 tts_provider: str, on_stt_lost: Callable[[], Awaitable[None]]):
        self.ctx, self.recorder = ctx, recorder
        self._tasks: set[asyncio.Task] = set()
        self.session = AgentSession(
            stt=stt,
            tts=tts,
            vad=vad,
            user_away_timeout=None,
            transcription_timeout=5.0,
            turn_handling={
                # "v1-mini" runs locally; the default would call LiveKit Cloud in dev mode
                "turn_detection": inference.TurnDetector(version="v1-mini"),
                "endpointing": ENDPOINTING,
                "interruption": {"enabled": False},  # questions are not talked over
                "preemptive_generation": {"enabled": False},
            },
            conn_options=SessionConnectOptions(
                stt_conn_options=APIConnectOptions(max_retry=STT_MAX_RETRIES),
                tts_conn_options=APIConnectOptions(max_retry=TTS_MAX_RETRIES),
                max_unrecoverable_errors=1_000_000,  # failures are handled here, not by closing
            ),
        )
        self.voice = Voice(self.session)

        def on_tts(metrics) -> None:
            self.run(recorder.on_speech(tts_provider, tts.model, metrics, self._line_turn()))

        stt.on("metrics_collected", lambda m: self.run(recorder.on_usage(m.audio_duration)))
        tts.on("metrics_collected", on_tts)
        self.session.on("user_transcription_timeout", lambda _: self.run(recorder.on_no_transcript()))
        self.session.on("user_state_changed", self._on_user_state)

        @self.session.on("error")
        def on_error(event) -> None:
            error = event.error
            if error.type == "stt_error":
                self.run(recorder.on_provider_error("STT", recorder.provider, recorder.model))
                if not error.recoverable:
                    log("stt_failed", recorder.session_id, error=type(error.error).__name__)
                    self.run(recorder.on_failure())
                    self.run(on_stt_lost())
            elif error.type == "tts_error":
                self.run(recorder.on_provider_error("TTS", tts_provider, tts.model, self._line_turn()))
                if not error.recoverable:
                    log("tts_failed", recorder.session_id, error=type(error.error).__name__)
                    self.voice.failed = True

    def _line_turn(self):
        """The interviewer turn being spoken, read when the event happens."""
        return self.recorder.interview.line_turn_id if self.recorder.interview else None

    def run(self, coro) -> None:
        task = asyncio.create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    def _on_user_state(self, event) -> None:
        if self.recorder.interview:
            self.recorder.interview.candidate_speaking(event.new_state == "speaking")

    def _on_message(self, message) -> None:
        metrics = message.metrics
        now = time.time()
        self.run(self.recorder.on_turn(
            message.text_content or "", message.transcript_confidence,
            metrics.get("started_speaking_at", now), metrics.get("stopped_speaking_at", now),
            metrics.get("transcription_delay"),
        ))

    async def start(self, candidate: str) -> None:
        await self.session.start(
            _Listener(self._on_message),
            room=self.ctx.room,
            room_options=room_io.RoomOptions(
                participant_identity=candidate,  # never transcribe the interviewer itself
                close_on_disconnect=False,  # the 60 s reconnect grace applies
            ),
            session_host=False,  # unused remote debugging channel; it logs noise on room close
            record=False,
        )

    async def close(self) -> None:
        await self.session.aclose()  # flushes the last turn
        if self._tasks:
            await asyncio.wait(self._tasks, timeout=5)
        await self.recorder.drain()
