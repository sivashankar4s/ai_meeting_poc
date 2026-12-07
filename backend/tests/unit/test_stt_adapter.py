import pytest
from pydantic import ValidationError

from app.ai.stt import create_stt, load_keyterms
from app.config.settings import Settings

BASE = dict(_env_file=None, livekit_url="ws://x", livekit_api_key="k", livekit_api_secret="s",
            database_url="postgresql+asyncpg://x", app_base_url="http://x")


def test_factory_selects_provider():
    assert create_stt(Settings(**BASE, stt_provider="fake"), []).provider == "fake"
    stt = create_stt(Settings(**BASE, stt_provider="deepgram", stt_api_key="dg-secret"), ["JVM"])
    assert stt.provider.lower() == "deepgram" and stt.model == "nova-3"


def test_bad_configuration_fails_without_leaking_the_key():
    with pytest.raises(ValidationError, match="STT_API_KEY"):
        Settings(**BASE, stt_provider="deepgram")
    with pytest.raises(ValidationError):
        Settings(**BASE, stt_provider="nope")
    settings = Settings(**BASE, stt_provider="deepgram", stt_api_key="dg-secret")
    assert "dg-secret" not in repr(settings)


def test_keyterms_by_role():
    assert "JVM" in load_keyterms("Senior Java Developer")
    assert load_keyterms("Unknown") == []
