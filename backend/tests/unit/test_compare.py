import csv
from collections import Counter

import pytest
import yaml

from app.ai.llm import LLMReply
from app.config.settings import Settings
from app.evaluation import compare
from app.evaluation.schema import EvaluationResult

SETTINGS = Settings(_env_file=None, livekit_url="ws://x", livekit_api_key="k", livekit_api_secret="s",
                    database_url="postgresql+asyncpg://x", app_base_url="http://x",
                    llm_provider="anthropic", llm_api_key="sk-secret")
OPUS, HAIKU = "claude-opus-5-5", "claude-haiku-5-5"


def answer(**over):
    base = {"id": "q3-correct", "question_id": 3, "answer_text": "Callable returns a value.",
            "category": "correct", "expected_assessment": "STRONG", "labelled_by": "competency lead"}
    return {**base, **over}


def reply(model, assessment="STRONG", **over):
    result = EvaluationResult(assessment=assessment, demonstrated_concepts=[], missing_concepts=[],
                              rationale="r", confidence=0.9, proposed_action="NEXT_QUESTION",
                              follow_up_question=None)
    return LLMReply(**{"result": result, "model": model, "input_tokens": 1000, "output_tokens": 100, **over})


class Models:
    """Stand-in factory: each model answers from its own function of the call number."""

    def __init__(self, **behaviour):
        self.behaviour, self.calls = behaviour, []

    def __call__(self, settings, model):
        outer = self

        class _LLM:
            async def evaluate(self, data):
                outer.calls.append((model, data))
                number = sum(m == model for m, _ in outer.calls)
                return outer.behaviour.get(model, lambda n: reply(model))(number)

        return _LLM()


def run(tmp_path, answers, factory, *extra, models=f"{OPUS},{HAIKU}", repeat=1, yes=True):
    path = tmp_path / "answers.yaml"
    path.write_text(yaml.safe_dump(answers), encoding="utf-8")
    argv = ["--kind", "llm", "--models", models, "--repeat", str(repeat), "--answers", str(path),
            "--out", str(tmp_path / "out"), *(["--yes"] if yes else []), *extra]
    return compare.main(argv, settings=SETTINGS, llm_factory=factory)


def rows(tmp_path):
    [path] = (tmp_path / "out").glob("llm-*.csv")
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def summary(tmp_path):
    [path] = (tmp_path / "out").glob("llm-*.md")
    return path.read_text(encoding="utf-8")


def line(text, label):
    return next(row for row in text.splitlines() if row.startswith(f"| {label} |"))


def test_shipped_answer_set_is_balanced_and_valid():
    profile = compare.load_profile()
    answers = compare.load_answers(compare.ANSWERS, profile)
    assert Counter(a["category"] for a in answers) == dict.fromkeys(compare.CATEGORIES, 5)
    assert len({a["id"] for a in answers}) == len(answers) == 20


@pytest.mark.parametrize("bad", [
    {"category": "great"}, {"expected_assessment": "UNCLEAR"}, {"question_id": 0}, {"question_id": 99},
    {"answer_text": "  "}, {"labelled_by": ""}, {"id": ""},
])
def test_bad_answer_file_exits_2_without_calls(tmp_path, bad):
    factory = Models()
    assert run(tmp_path, [answer(**bad)], factory) == 2
    assert factory.calls == []


def test_duplicate_ids_and_bad_arguments_exit_2(tmp_path):
    factory = Models()
    assert run(tmp_path, [answer(), answer()], factory) == 2
    assert run(tmp_path, [answer()], factory, models=" ") == 2
    assert run(tmp_path, [answer()], factory, repeat=0) == 2
    assert factory.calls == []


def test_without_yes_only_the_estimate_is_printed(tmp_path, capsys):
    factory = Models()
    assert run(tmp_path, [answer()], factory, repeat=3, yes=False) == 0
    out = capsys.readouterr().out
    # 3 x (1200 x $4 + 500 x $20) + 3 x (1200 x $0.10 + 500 x $0.50), per million
    assert "6 calls" in out and "$0.0455" in out and "--yes" in out
    assert factory.calls == [] and not (tmp_path / "out").exists()


def test_every_model_gets_identical_input(tmp_path):
    factory = Models()
    assert run(tmp_path, [answer()], factory, repeat=2) == 0
    assert Counter(model for model, _ in factory.calls) == {OPUS: 2, HAIKU: 2}
    assert len({data.model_dump_json() for _, data in factory.calls}) == 1


def test_failures_become_rows_and_the_run_continues(tmp_path):
    def haiku(n):
        if n == 1:
            raise RuntimeError("boom sk-secret")
        if n == 2:
            return LLMReply(None, HAIKU, outcome="TIMEOUT")
        bad = reply(HAIKU)
        bad.result = bad.result.model_copy(update={"missing_concepts": ["not an expected concept"]})
        return bad

    assert run(tmp_path, [answer()], Models(**{HAIKU: haiku}), models=HAIKU, repeat=3) == 0
    got = rows(tmp_path)
    assert [r["outcome"] for r in got] == ["ERROR", "TIMEOUT", "INVALID"]
    assert [r["agrees"] for r in got] == ["no", "no", "no"]
    assert [r["output_assessment"] for r in got] == ["", "", ""]
    assert got[0]["cost_usd"] == "" and got[2]["cost_usd"] == "0.000150"  # unusable output is still billed
    assert "sk-secret" not in str(got) + summary(tmp_path)


def test_summary_compares_models_side_by_side(tmp_path):
    haiku = lambda n: reply(HAIKU, "STRONG" if n == 1 else "INCORRECT")
    assert run(tmp_path, [answer()], Models(**{HAIKU: haiku}), repeat=2) == 0
    text = summary(tmp_path)
    assert line(text, "Model") == f"| Model | {OPUS} | {HAIKU} |"
    assert line(text, "Agreement with label") == "| Agreement with label | 100% | 50% |"
    assert line(text, "Same result on every repeat") == "| Same result on every repeat | 100% | 0% |"
    assert line(text, "Failed or invalid calls") == "| Failed or invalid calls | 0% | 0% |"
    assert "ms" in line(text, "Latency p50") and "ms" in line(text, "Latency p90")
    assert line(text, "Total cost") == "| Total cost | $0.0120 | $0.0003 |"
    assert line(text, "q3-correct") == "| q3-correct | STRONG | STRONG, STRONG | STRONG, INCORRECT |"
    assert "unvalidated" not in text


def test_requested_model_kept_when_another_answers_and_unknown_price_stays_unknown(tmp_path):
    fallback = lambda n: reply("some-other-model")
    assert run(tmp_path, [answer(labelled_by="unvalidated")], Models(**{OPUS: fallback}), models=OPUS) == 0
    [row] = rows(tmp_path)
    assert (row["requested_model"], row["model"], row["cost_usd"]) == (OPUS, "some-other-model", "")
    text = summary(tmp_path)
    assert line(text, "Total cost") == "| Total cost | unknown |"
    assert line(text, "Same result on every repeat") == "| Same result on every repeat | n/a |"
    assert "unvalidated" in text


def test_columns_follow_the_data_model(tmp_path):
    assert run(tmp_path, [answer()], Models(), models=OPUS) == 0
    [row] = rows(tmp_path)
    assert list(row) == compare.COLUMNS
    assert row["provider"] == "anthropic" and row["input_id"] == "q3-correct" and row["repeat"] == "1"
    assert row["units"] == "input_tokens=1000;output_tokens=100" and row["agrees"] == "yes"
    assert int(row["latency_ms"]) >= 0 and row["run_id"]


def test_missing_settings_exit_2(tmp_path, monkeypatch):
    monkeypatch.setattr(compare, "Settings", lambda: Settings(_env_file=None))
    for name in ("LIVEKIT_URL", "DATABASE_URL"):
        monkeypatch.delenv(name, raising=False)
    assert compare.main(["--kind", "llm", "--models", OPUS]) == 2


def test_speech_comparisons_are_not_available_yet(capsys):
    assert compare.main(["--kind", "stt", "--models", "deepgram:nova-3"], settings=SETTINGS) == 2
    assert "not implemented" in capsys.readouterr().err


def test_stand_in_estimate_is_free_not_unknown():
    assert "estimated cost $0.0000," in compare.estimate("fake", [OPUS, HAIKU], 3)
