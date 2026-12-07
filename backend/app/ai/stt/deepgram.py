from livekit.plugins import deepgram

from app.config.settings import Settings


def create(settings: Settings, keyterms: list[str]) -> deepgram.STT:
    extra = {}
    if settings.stt_model.startswith("nova-3"):  # other models reject key terms
        extra["keyterm"] = keyterms
    return deepgram.STT(
        model=settings.stt_model,
        language="en",
        interim_results=True,
        api_key=settings.stt_api_key.get_secret_value(),
        **extra,
    )
