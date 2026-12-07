"""Speech-to-text adapters, chosen by configuration. Returns a LiveKit STT component."""

from pathlib import Path

import yaml
from livekit.agents import stt

from app.config.settings import Settings

KEYTERMS = Path(__file__).resolve().parents[2] / "config" / "keyterms.yaml"


def load_keyterms(role: str) -> list[str]:
    return yaml.safe_load(KEYTERMS.read_text(encoding="utf-8")).get(role, [])


def create_stt(settings: Settings, keyterms: list[str]) -> stt.STT:
    if settings.stt_provider == "deepgram":
        from app.ai.stt.deepgram import create

        return create(settings, keyterms)
    from app.ai.stt.fake import FakeSTT

    return FakeSTT(fail=settings.stt_model == "fail")
