"""Text-to-speech adapters, chosen by configuration. Returns a LiveKit TTS component."""

from livekit.agents import tts

from app.config.settings import Settings


def create_tts(settings: Settings) -> tts.TTS:
    if settings.tts_provider == "deepgram":
        from app.ai.tts.deepgram import create

        return create(settings)
    from app.ai.tts.fake import FakeTTS

    return FakeTTS(fail=settings.tts_voice == "fail")
