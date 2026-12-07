import uuid

from sqlalchemy import select

from app.persistence.models import Capability, Outcome, ProviderUsage
from app.telemetry.logging import log
from app.telemetry.pricing import price_row


async def record(db, session_id: uuid.UUID, capability: Capability, provider: str, model: str, *,
                 turn_id: uuid.UUID | None = None, audio_seconds: float | None = None,
                 characters: int | None = None, input_tokens: int | None = None,
                 output_tokens: int | None = None, cache_read_tokens: int | None = None,
                 latency_ms: int | None = None, outcome: Outcome = Outcome.OK,
                 attempt: int = 1) -> None:
    row = ProviderUsage(
        session_id=session_id, capability=capability, provider=provider, model=model,
        turn_id=turn_id, audio_seconds=audio_seconds, characters=characters,
        input_tokens=input_tokens, output_tokens=output_tokens,
        cache_read_tokens=cache_read_tokens, latency_ms=latency_ms, outcome=outcome,
        attempt=attempt,
    )
    price_row(row)
    db.add(row)
    await db.commit()
    log("provider_call", session_id, usage_id=row.id, turn_id=turn_id, capability=capability,
        provider=provider, model=model, latency_ms=latency_ms, outcome=outcome)


async def link_turn(db, session_id: uuid.UUID, capability: Capability, turn_id: uuid.UUID,
                    latency_ms: int | None) -> None:
    """Attach a turn and its latency to the newest usage row that has no turn yet."""
    row = await db.scalar(
        select(ProviderUsage)
        .where(ProviderUsage.session_id == session_id, ProviderUsage.capability == capability,
               ProviderUsage.turn_id.is_(None), ProviderUsage.outcome == Outcome.OK)
        .order_by(ProviderUsage.created_at.desc())
        .limit(1)
    )
    if row:
        row.turn_id, row.latency_ms = turn_id, latency_ms
        await db.commit()
        log("provider_call_linked", session_id, usage_id=row.id, turn_id=turn_id)
