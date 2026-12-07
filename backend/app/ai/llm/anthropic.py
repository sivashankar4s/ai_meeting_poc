import anthropic
from pydantic import ValidationError

from app.ai.llm import LLMReply
from app.evaluation.prompt import SYSTEM
from app.evaluation.schema import EvaluationInput, EvaluationResult

TIMEOUT_SECONDS = 8.0
MAX_TOKENS = 2000  # includes thinking
EFFORT = "low"
# server-side refusal fallback is offered for these model families only
FALLBACK_MODELS = ("claude-opus-5", "claude-sonnet-5-5", "claude-fable-5")


class AnthropicLLM:
    def __init__(self, model: str, api_key: str, client: anthropic.AsyncAnthropic | None = None):
        self.model = model
        # retries are done by the evaluator, so each attempt is counted
        self._client = client or anthropic.AsyncAnthropic(
            api_key=api_key, max_retries=0, timeout=TIMEOUT_SECONDS
        )

    async def evaluate(self, data: EvaluationInput) -> LLMReply:
        request = dict(
            model=self.model,
            max_tokens=MAX_TOKENS,
            system=SYSTEM,
            messages=[{"role": "user", "content": data.model_dump_json()}],
            output_format=EvaluationResult,
            output_config={"effort": EFFORT},
        )
        try:
            if self.model.startswith(FALLBACK_MODELS):
                response = await self._client.beta.messages.parse(
                    **request, betas=["server-side-fallback-2026-07-01"], fallbacks="default"
                )
            else:
                response = await self._client.messages.parse(**request)
        except anthropic.APITimeoutError:
            return LLMReply(None, self.model, outcome="TIMEOUT")
        except anthropic.APIError:
            return LLMReply(None, self.model, outcome="ERROR")
        except ValidationError:  # truncated or off-schema output
            return LLMReply(None, self.model, outcome="ERROR")

        usage = response.usage
        reply = LLMReply(
            None, response.model, usage.input_tokens, usage.output_tokens,
            getattr(usage, "cache_read_input_tokens", None),
        )
        if response.stop_reason == "refusal":
            reply.outcome = "REFUSED"
        elif response.stop_reason == "max_tokens" or response.parsed_output is None:
            reply.outcome = "ERROR"
        else:
            reply.result = response.parsed_output
        return reply
