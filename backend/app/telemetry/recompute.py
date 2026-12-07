"""Recalculate stored costs after pricing.yaml changes.

Usage: uv run python -m app.telemetry.recompute [--session ID]
"""

import argparse
import asyncio
import uuid

from sqlalchemy import select

from app.persistence.models import ProviderUsage
from app.telemetry.pricing import price_row


async def recompute(db, session_id: uuid.UUID | None = None) -> int:
    query = select(ProviderUsage)
    if session_id:
        query = query.where(ProviderUsage.session_id == session_id)
    rows = (await db.execute(query)).scalars().all()
    for row in rows:
        price_row(row)
    await db.commit()
    return len(rows)


async def main(session_id: uuid.UUID | None) -> None:
    from app.config.settings import get_settings
    from app.persistence.db import make_engine, make_session_factory

    engine = make_engine(get_settings().database_url)
    async with make_session_factory(engine)() as db:
        print(f"Recomputed {await recompute(db, session_id)} usage rows.")
    await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--session", type=uuid.UUID)
    asyncio.run(main(parser.parse_args().session))
