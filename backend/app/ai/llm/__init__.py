"""LLM adapters, chosen by configuration. Independent of LiveKit."""

from dataclasses import dataclass

from app.config.settings import Settings
from app.evaluation.schema import EvaluationResult


@dataclass
class LLMReply:
    result: EvaluationResult | None
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    cache_read_tokens: int | None = None
    outcome: str = "OK"  # OK, ERROR, TIMEOUT, REFUSED


def create_llm(settings: Settings, model: str | None = None):
    if settings.llm_provider == "anthropic":
        from app.ai.llm.anthropic import AnthropicLLM

        return AnthropicLLM(model or settings.llm_model, settings.llm_api_key.get_secret_value())
    from app.ai.llm.fake import FakeLLM

    return FakeLLM(settings.llm_model)
