from livekit.plugins import deepgram

from app.config.settings import Settings


def create(settings: Settings) -> deepgram.TTS:
    return deepgram.TTS(model=settings.tts_voice, api_key=settings.tts_api_key.get_secret_value())
