from livekit.plugins import deepgram

from app.config.settings import Settings


def create(settings: Settings, keyterms: list[str]) -> deepgram.STT:
    return deepgram.STT(
        model=settings.stt_model,
        language="en",
        interim_results=True,
        keyterm=keyterms,
        api_key=settings.stt_api_key.get_secret_value(),
    )
