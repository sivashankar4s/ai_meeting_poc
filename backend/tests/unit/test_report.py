import pytest

from app.sessions.report import build_report
from tests.report_data import seeded


async def report(factory, sid):
    async with factory() as db:
        return await build_report(db, sid)


async def test_completed_report_has_everything(factory):
    sid = await seeded(factory)
    r = await report(factory, sid)
    assert r["session"]["id"] == sid and r["session"]["candidate_ref"] == "t"
    assert (r["session"]["status"], r["session"]["end_reason"]) == ("COMPLETED", "all_questions_done")
    assert r["session"]["duration_seconds"] is not None and r["session"]["role"] == "Senior Java Developer"
    assert r["profile"]["experience_years"] == 8 and r["profile"]["topics"]
    first, second, third = r["questions"][:3]
    assert [a["text"] for a in first["answers"]] == ["part one", "part two", "like this"]
    assert [f["text"] for f in first["followups"]] == ["How so?"]
    assert [e["assessment"] for e in first["evaluations"]] == ["PARTIALLY_CORRECT", "STRONG"]
    assert len(first["evaluations"][0]["answer_turn_ids"]) == 2
    assert first["evaluations"][0]["demonstrated_concepts"] == ["a"]
    assert second["status"] == "SKIPPED" and second["evaluations"][0]["assessment"] == "NOT_ASSESSED"
    assert third["status"] == "NOT_ASKED" and len(r["questions"]) == 5
    assert [t["sequence"] for t in r["transcript"]] == list(range(1, 8))
    assert "not for hiring" in r["notice"] and r["assumptions"]


async def test_totals_unknowns_and_latency(factory):
    r = await report(factory, await seeded(factory))
    usage = r["usage"]
    llm, stt, tts = (usage["by_capability"][k] for k in ("LLM", "STT", "TTS"))
    assert llm["calls"] == 2 and llm["unknown_cost_calls"] == 1 and llm["cost_usd"] == pytest.approx(0.014)
    assert llm["units"]["input_tokens"] == 1000 and llm["avg_latency_ms"] == 5000
    assert stt["cost_usd"] == pytest.approx(0.0061) and tts["cost_usd"] == pytest.approx(0.030)
    assert usage["total_cost_usd"] == pytest.approx(0.0501) and usage["cost_complete"] is False
    assert usage["pricing_as_of"] == "2026-12-07"
    assert r["latency"] == {"turns": 10, "p90_ms": 1600}
    assert [f["outcome"] for f in r["failures"] if f["capability"] == "LLM"] == ["TIMEOUT"]


@pytest.mark.parametrize("end,status", [("candidate", "ENDED_BY_CANDIDATE"), ("fail", "FAILED")])
async def test_partial_sessions(factory, end, status):
    r = await report(factory, await seeded(factory, end=end))
    assert r["session"]["status"] == status
    assert any(q["status"] == "NOT_ASKED" for q in r["questions"])


async def test_nothing_asked(factory):
    r = await report(factory, await seeded(factory, end="candidate", asked=False))
    assert [q["status"] for q in r["questions"]] == ["NOT_ASKED"] * 5 and r["transcript"] == []
    assert r["usage"]["total_cost_usd"] == 0 and r["usage"]["cost_complete"] is True
    assert r["latency"] == {"turns": 0, "p90_ms": None}


async def test_recompute_fills_rows_written_without_a_price(factory):
    from app.persistence.models import ProviderUsage
    from app.telemetry.recompute import recompute
    from sqlalchemy import select, update

    sid = await seeded(factory)
    async with factory() as db:
        await db.execute(update(ProviderUsage).values(estimated_cost_usd=None, price_as_of=None))
        await db.commit()
        assert await recompute(db, sid) == 4
        rows = (await db.execute(select(ProviderUsage))).scalars().all()
    assert sum(r.estimated_cost_usd is not None for r in rows) == 3
