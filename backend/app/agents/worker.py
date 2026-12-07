import asyncio
import contextlib
import json

from livekit import rtc
from livekit.agents import AgentServer, JobContext, JobProcess, cli
from livekit.plugins import silero
from sqlalchemy import select

from app.agents.audio import SPEECH_FRAMES_REQUIRED, is_speech
from app.agents.interview import InterviewLoop
from app.agents.presence import Presence
from app.agents.transcription import TranscriptRecorder, VoicePipeline
from app.ai.llm import create_llm
from app.ai.stt import create_stt, load_keyterms
from app.ai.tts import create_tts
from app.config.settings import get_settings
from app.persistence.db import make_engine, make_session_factory
from app.persistence.models import FINAL_STATES, InterviewSession, SessionStatus
from app.sessions import lifecycle
from app.sessions.livekit import AGENT_NAME
from app.telemetry.logging import log, setup_logging

settings = get_settings()
if "deepgram" in (settings.stt_provider, settings.tts_provider):
    from livekit.plugins import deepgram  # noqa: F401  plugins must register on the main thread

server = AgentServer(
    ws_url=settings.livekit_url,
    api_key=settings.livekit_api_key,
    api_secret=settings.livekit_api_secret.get_secret_value(),
    host="127.0.0.1",
)
TOPIC = "interview.events"


def prewarm(process: JobProcess) -> None:
    process.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session(agent_name=AGENT_NAME)
async def interviewer(ctx: JobContext) -> None:
    setup_logging()
    engine = make_engine(settings.database_url)  # one per job: jobs have their own event loop
    factory = make_session_factory(engine)

    async with factory() as db:
        row = await db.scalar(
            select(InterviewSession).where(InterviewSession.room_name == ctx.job.room.name)
        )
        if row is not None and row.status == SessionStatus.IN_PROGRESS:
            # a previous agent died mid-interview; do not restart it from the beginning
            await lifecycle.fail(db, row.id, "agent_restarted")
    if row is None or row.status in FINAL_STATES or row.status == SessionStatus.IN_PROGRESS:
        log("job_ignored", row.id if row else None)
        await engine.dispose()
        ctx.shutdown()
        return
    session_id = row.id
    candidate = f"candidate-{session_id}"
    tasks: set[asyncio.Task] = set()
    heard = False
    interview: InterviewLoop | None = None
    interview_task: asyncio.Task | None = None
    pipeline: VoicePipeline | None = None

    def run(coro) -> asyncio.Task:
        task = asyncio.create_task(coro)
        tasks.add(task)
        task.add_done_callback(tasks.discard)
        return task

    async def publish(event: dict) -> None:
        # the room may already be gone while the job is closing
        with contextlib.suppress(Exception):
            await ctx.room.local_participant.publish_data(json.dumps(event), reliable=True, topic=TOPIC)

    async def finish() -> None:
        await asyncio.sleep(1)  # let the last audio and events arrive
        await ctx.delete_room()

    async def fail(reason: str) -> None:
        async with factory() as db:
            if await lifecycle.fail(db, session_id, reason):
                await publish({"type": "state", "status": "FAILED", "end_reason": reason})
                await finish()

    presence = Presence(lambda: fail("connection_lost"))

    async def listen(track: rtc.Track) -> None:
        nonlocal heard
        loud = 0
        stream = rtc.AudioStream(track, sample_rate=16000, num_channels=1)
        try:
            async for event in stream:
                if heard:
                    break
                loud = loud + 1 if is_speech(bytes(event.frame.data)) else 0
                if loud >= SPEECH_FRAMES_REQUIRED:
                    heard = True
                    log("mic_detected", session_id)
                    await publish({"type": "mic_detected"})
        finally:
            await stream.aclose()

    @ctx.room.on("track_subscribed")
    def on_track(track, _publication, participant) -> None:
        if participant.identity == candidate and track.kind == rtc.TrackKind.KIND_AUDIO:
            run(listen(track))

    @ctx.room.on("participant_connected")
    def on_connected(participant) -> None:
        if participant.identity == candidate:
            log("candidate_connected", session_id)
            presence.joined()
            if interview:
                interview.set_connected(True)
            # a rejoining candidate needs the current state again
            status = SessionStatus.IN_PROGRESS if interview else SessionStatus.JOINED
            run(publish({"type": "state", "status": status}))

    @ctx.room.on("participant_disconnected")
    def on_disconnected(participant) -> None:
        if participant.identity == candidate:
            log("candidate_disconnected", session_id)
            presence.left()
            if interview:
                interview.set_connected(False)

    async def stop() -> None:
        presence.joined()
        if interview_task and not interview_task.done():
            interview_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await interview_task
        if pipeline:
            await pipeline.close()
        await engine.dispose()

    ctx.add_shutdown_callback(stop)  # one callback, so the database outlives what writes to it
    await ctx.connect()
    await ctx.wait_for_participant(identity=candidate)
    async with factory() as db:
        await lifecycle.mark_joined(db, session_id)
    await publish({"type": "state", "status": SessionStatus.JOINED})

    snapshot = row.profile_snapshot
    try:
        stt = create_stt(settings, load_keyterms(snapshot["role"]))
        tts = create_tts(settings)
        log("providers_ready", session_id, stt=settings.stt_provider, tts=settings.tts_provider,
            llm=settings.llm_provider)
        recorder = TranscriptRecorder(factory, session_id, publish, settings.stt_provider, stt.model)
        pipeline = VoicePipeline(ctx, recorder, stt, tts, ctx.proc.userdata["vad"],
                                 tts_provider=settings.tts_provider, on_stt_lost=lambda: fail("stt_failed"))
        await pipeline.start(candidate)

        interview = InterviewLoop(
            factory, session_id, snapshot, pipeline.voice, publish, create_llm(settings), finish,
            llm_provider=settings.llm_provider,
            duration_seconds=min(snapshot["duration_minutes"], settings.max_interview_minutes) * 60,
        )
    except Exception as exc:
        # without this the candidate sees "connected" and nothing ever happens
        log("provider_setup_failed", session_id, error=type(exc).__name__)
        await fail("provider_setup_failed")
        raise
    recorder.interview = interview

    async def retry_speech(_data) -> str:
        if interview.last_line:
            run(pipeline.voice.say(interview.last_line))
        return "ok"

    ctx.room.local_participant.register_rpc_method("retry_speech", retry_speech)

    async def conduct() -> None:
        try:
            await interview.run()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            log("interview_error", session_id, error=type(exc).__name__)
            await fail("internal_error")
            raise

    interview_task = run(conduct())


if __name__ == "__main__":
    cli.run_app(server)
