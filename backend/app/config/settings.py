from functools import lru_cache
from pathlib import Path

from typing import Literal

from pydantic import SecretStr, ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    livekit_url: str
    livekit_api_key: str
    livekit_api_secret: SecretStr
    database_url: str
    app_base_url: str
    stt_provider: Literal["deepgram", "fake"] = "fake"
    stt_model: str = "nova-3"
    stt_api_key: SecretStr | None = None
    llm_provider: Literal["anthropic", "fake"] = "fake"
    llm_model: str = "claude-opus-5-5"
    llm_api_key: SecretStr | None = None
    tts_provider: Literal["deepgram", "fake"] = "fake"
    tts_voice: str = "aura-2-andromeda-en"
    tts_api_key: SecretStr | None = None
    max_interview_minutes: float = 10

    @model_validator(mode="after")
    def no_test_values_with_real_providers(self):
        for provider, real, name in (("stt_provider", "deepgram", "stt_model"),
                                     ("llm_provider", "anthropic", "llm_model"),
                                     ("tts_provider", "deepgram", "tts_voice")):
            value = getattr(self, name)
            if getattr(self, provider) == real and value in ("fail", "timeout", "invalid"):
                raise ValueError(f"{name.upper()}={value} is a stand-in test value; set a real one")
        return self

    @model_validator(mode="after")
    def providers_have_keys(self):
        for capability, real in (("stt", "deepgram"), ("llm", "anthropic"), ("tts", "deepgram")):
            key = getattr(self, f"{capability}_api_key")
            if getattr(self, f"{capability}_provider") == real and not (key and key.get_secret_value()):
                raise ValueError(f"{capability.upper()}_API_KEY is required when {capability.upper()}_PROVIDER={real}")
        return self


@lru_cache
def get_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as exc:
        missing = ", ".join(str(e["loc"][0]).upper() if e["loc"] else e["msg"] for e in exc.errors())
        raise SystemExit(f"Missing or invalid settings: {missing}. Copy .env.example to .env.") from None
