from decimal import Decimal

from app.telemetry.pricing import cost, load_prices

PRICES = load_prices()


def llm(model="claude-opus-5-5", **units):
    return cost("LLM", "anthropic", model, units, PRICES)


def test_cost_per_unit_type():
    value, as_of = llm(input_tokens=1000, output_tokens=500, cache_read_tokens=None)
    assert value == Decimal("0.014") and str(as_of) == "2026-11-03"
    assert llm(input_tokens=0, output_tokens=0, cache_read_tokens=1_000_000)[0] == Decimal("0.2")
    stt = cost("STT", "deepgram", "nova-3", {"audio_seconds": 600}, PRICES)[0]
    assert stt == Decimal("0.061")  # 10 minutes of base plus keyterm add-on
    tts = cost("TTS", "deepgram", "aura-2-andromeda-en", {"characters": 2000}, PRICES)[0]
    assert tts == Decimal("0.060")


def test_unknown_is_never_zero():
    assert llm("some-new-model", input_tokens=10, output_tokens=10)[0] is None
    assert llm(input_tokens=None, output_tokens=None)[0] is None  # failed attempt, no units
    assert cost("STT", "deepgram", "nova-3", {"audio_seconds": None}, PRICES)[0] is None
    assert cost("TTS", "deepgram", "nova-3", {"characters": 10}, PRICES)[0] is None
    assert llm("claude-opus-4-8", input_tokens=1, output_tokens=1, cache_read_tokens=5)[0] is None


def test_stand_ins_cost_nothing():
    assert cost("LLM", "fake", "fake-llm", {"input_tokens": None}, PRICES)[0] == 0
