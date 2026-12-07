"""How many of the script's technical terms appear in a session's stored transcript.

Usage: uv run python -m app.evaluation.accuracy <session_id>
"""

import asyncio
import re
import sys
import uuid
from collections import Counter
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "tests" / "audio" / "script.md"


def normalise(text: str) -> str:
    return " " + " ".join(re.findall(r"[a-z0-9]+", text.lower())) + " "


def script_terms(markdown: str) -> list[str]:
    lines = [line for line in markdown.splitlines() if re.match(r"\d+\.", line)]
    return [term for line in lines for term in re.findall(r"\*\*(.+?)\*\*", line)]


def score(terms: list[str], transcript: str) -> tuple[int, list[str]]:
    """Each expected occurrence needs its own match in the transcript."""
    text, found, missed = normalise(transcript), 0, []
    for term, expected in Counter(terms).items():
        hits = min(expected, len(re.findall(f"(?={re.escape(normalise(term))})", text)))
        found += hits
        missed += [term] * (expected - hits)
    return found, missed


async def main(session_id: uuid.UUID) -> None:
    from app.config.settings import get_settings
    from app.persistence import turns
    from app.persistence.db import make_engine, make_session_factory

    engine = make_engine(get_settings().database_url)
    async with make_session_factory(engine)() as db:
        rows = await turns.list_turns(db, session_id)
    await engine.dispose()
    transcript = " ".join(r.text for r in rows if r.speaker == "CANDIDATE")
    terms = script_terms(SCRIPT.read_text(encoding="utf-8"))
    found, missed = score(terms, transcript)
    print(f"Technical terms found: {found}/{len(terms)} ({found / len(terms):.0%})")
    print("Missed:", ", ".join(missed) or "none")


if __name__ == "__main__":
    asyncio.run(main(uuid.UUID(sys.argv[1])))
