"""Estimated cost of one provider call. Unknown is None, never zero."""

from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import yaml

PRICE_FILE = Path(__file__).resolve().parents[1] / "config" / "pricing.yaml"
MILLION, THOUSAND, MINUTE = Decimal(1_000_000), Decimal(1000), Decimal(60)


@lru_cache
def load_prices(path: Path = PRICE_FILE) -> tuple[dict, ...]:
    return tuple(yaml.safe_load(path.read_text(encoding="utf-8")))


def _find(capability: str, provider: str, model: str, prices) -> dict | None:
    candidates = [p for p in prices if p["capability"] == capability and p["provider"] == provider]
    exact = next((p for p in candidates if p["model"] == model), None)
    return exact or next(
        (p for p in candidates if p.get("model_prefix") and model.startswith(p["model"])), None
    )


def _amount(capability: str, price: dict, units: dict) -> Decimal | None:
    if capability == "LLM":
        used_in, used_out = units.get("input_tokens"), units.get("output_tokens")
        cached = units.get("cache_read_tokens") or 0
        if used_in is None or used_out is None or (cached and "cache_read" not in price):
            return None
        total = used_in * Decimal(price["input"]) + used_out * Decimal(price["output"])
        if cached:
            total += cached * Decimal(price["cache_read"])
        return total / MILLION
    if capability == "STT":
        seconds = units.get("audio_seconds")
        if seconds is None:
            return None
        per_minute = Decimal(price["per_minute"]) + Decimal(price.get("addon_per_minute", "0"))
        return Decimal(str(seconds)) / MINUTE * per_minute
    characters = units.get("characters")
    return None if characters is None else characters / THOUSAND * Decimal(price["per_1k_characters"])


def cost(capability: str, provider: str, model: str, units: dict,
         prices=None) -> tuple[Decimal | None, date | None]:
    price = _find(capability, provider, model, load_prices() if prices is None else prices)
    if price is None:
        return None, None
    if price.get("stand_in"):
        return Decimal(0), price["as_of"]
    amount = _amount(capability, price, units)
    if amount is None:
        return None, None
    return amount.quantize(Decimal("0.000001")), price["as_of"]


def price_row(row) -> None:
    """Set cost and price date on a ProviderUsage row."""
    row.estimated_cost_usd, row.price_as_of = cost(
        row.capability, row.provider, row.model,
        {name: getattr(row, name) for name in
         ("input_tokens", "output_tokens", "cache_read_tokens", "audio_seconds", "characters")},
    )
