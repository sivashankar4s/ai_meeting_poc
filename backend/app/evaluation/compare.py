"""Runs the same labelled answers through several models and compares them.

Usage: uv run python -m app.evaluation.compare --kind llm --models a,b --repeat 3 [--yes]

Without --yes only the number of calls and an estimated cost are printed. The adapters are called
directly, one at a time, without retries and without the database: the CSV is the usage record.
"""

import argparse
import asyncio
import csv
import sys
import time
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import yaml
from pydantic import ValidationError

from app.ai.llm import LLMReply, create_llm
from app.config.settings import Settings
from app.evaluation.run_check import percentile
from app.evaluation.schema import EvaluationInput, check
from app.telemetry import pricing

BACKEND = Path(__file__).resolve().parents[2]
REPO = BACKEND.parent
ANSWERS = BACKEND / "tests" / "data" / "answers.yaml"
PROFILE = BACKEND / "app" / "config" / "profiles" / "senior_java.yaml"

CATEGORIES = ("correct", "partial", "incorrect", "incomplete")
LABELS = ("STRONG", "PARTIALLY_CORRECT", "INCORRECT", "NOT_DEMONSTRATED")
ASSUMED_UNITS = {"input_tokens": 1200, "output_tokens": 500}  # per call, for the estimate only
UNITS = ("input_tokens", "output_tokens", "cache_read_tokens")
COLUMNS = ["run_id", "provider", "requested_model", "model", "input_id", "repeat", "output_assessment",
           "agrees", "latency_ms", "units", "cost_usd", "outcome"]


def load_profile(path: Path = PROFILE) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_answers(path: Path, profile: dict) -> list[dict]:
    answers = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(answers, list) or not answers:
        raise ValueError(f"{path.name}: expected a list of answers")
    seen = set()
    for number, item in enumerate(answers, 1):
        def bad(field: str, number: int = number):
            raise ValueError(f"{path.name}, answer {number}: invalid {field}")

        for field in ("id", "answer_text", "labelled_by"):
            if not str(item.get(field) or "").strip():
                bad(field)
        if item["id"] in seen:
            bad("id (used twice)")
        seen.add(item["id"])
        if item.get("question_id") not in range(1, len(profile["questions"]) + 1):
            bad("question_id")
        if item.get("category") not in CATEGORIES:
            bad("category")
        if item.get("expected_assessment") not in LABELS:
            bad("expected_assessment")
    return answers


def evaluation_input(answer: dict, profile: dict) -> EvaluationInput:
    question = profile["questions"][answer["question_id"] - 1]
    return EvaluationInput(
        role=profile["role"], experience_years=profile["experience_years"], question=question["text"],
        expected_concepts=question["expected_concepts"], candidate_answer=answer["answer_text"],
        followup_allowed=profile["max_followups_per_question"] > 0,
    )


def money(known: list[Decimal], calls: int) -> str:
    """A partly unknown total is a lower bound, and must read as one."""
    if not known:
        return "unknown"
    text = f"${sum(known):.4f}"
    return text if len(known) == calls else f"at least {text}"


def estimate(provider: str, models: list[str], calls_per_model: int) -> str:
    known, unpriced = [], []
    for model in models:
        # the stand-in answers as "fake-llm" whichever model is asked for
        amount, _ = pricing.cost("LLM", provider, "fake-llm" if provider == "fake" else model, ASSUMED_UNITS)
        if amount is None:
            unpriced.append(model)
        else:
            known.append(amount * calls_per_model)
    total = money(known, len(models))
    note = f" (no price for {', '.join(unpriced)})" if unpriced else ""
    return (f"{calls_per_model * len(models)} calls to {provider}, estimated cost {total}{note}, assuming "
            f"{ASSUMED_UNITS['input_tokens']} input and {ASSUMED_UNITS['output_tokens']} output tokens each.")


async def call(llm, model: str, data: EvaluationInput) -> tuple[LLMReply, str, int]:
    """One attempt. Whatever goes wrong becomes an outcome, never a crash."""
    started = time.monotonic()
    try:
        reply = await llm.evaluate(data)
    except Exception as exc:  # noqa: BLE001
        # only the type: provider messages can echo request details
        print(f"  {model}: {type(exc).__name__}", file=sys.stderr)
        reply = LLMReply(None, model, outcome="ERROR")
    latency = round((time.monotonic() - started) * 1000)
    if reply.result is None:
        return reply, "", latency
    try:
        return reply, check(reply.result, data.expected_concepts).assessment, latency
    except ValueError:
        reply.outcome = "INVALID"
        return reply, "", latency


async def run(provider: str, llms: dict, answers: list[dict], profile: dict, repeat: int,
              run_id: str, path: Path) -> list[dict]:
    """Rows are written as they arrive, so an interrupted run keeps what it paid for."""
    rows = []
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, COLUMNS)
        writer.writeheader()
        # models take turns, so slow periods do not fall on one of them
        for number in range(1, repeat + 1):
            for answer in answers:
                data = evaluation_input(answer, profile)
                for requested, llm in llms.items():
                    reply, assessment, latency = await call(llm, requested, data)
                    units = {u: getattr(reply, u) for u in UNITS}
                    cost, _ = pricing.cost("LLM", provider, reply.model, units)
                    row = {
                        "run_id": run_id, "provider": provider, "requested_model": requested,
                        "model": reply.model, "input_id": answer["id"], "repeat": number,
                        "output_assessment": assessment,
                        "agrees": "yes" if assessment == answer["expected_assessment"] else "no",
                        "latency_ms": latency,
                        "units": ";".join(f"{k}={v}" for k, v in units.items() if v is not None),
                        "cost_usd": "" if cost is None else str(cost), "outcome": reply.outcome,
                    }
                    writer.writerow(row)
                    handle.flush()
                    rows.append(row)
                    print(f"  {len(rows)}: {requested} {answer['id']} {assessment or reply.outcome}")
    return rows


def _percent(part: int, whole: int) -> str:
    return f"{part / whole:.0%}"


def _tokens(rows: list[dict], name: str) -> str:
    values = [int(v) for r in rows for k, _, v in (p.partition("=") for p in r["units"].split(";")) if k == name]
    if not values:
        return "unknown"
    return f"{sum(values)}" if len(values) == len(rows) else f"at least {sum(values)}"


def _metrics(rows: list[dict], answers: list[dict], repeat: int) -> dict[str, str]:
    delays = [r["latency_ms"] for r in rows if r["outcome"] == "OK"]
    results = [{r["output_assessment"] or r["outcome"] for r in rows if r["input_id"] == a["id"]}
               for a in answers]
    return {
        "Agreement with label": _percent(sum(r["agrees"] == "yes" for r in rows), len(rows)),
        "Same result on every repeat":
            _percent(sum(len(s) == 1 for s in results), len(results)) if repeat > 1 else "n/a",
        "Failed or invalid calls": _percent(sum(r["outcome"] != "OK" for r in rows), len(rows)),
        "Latency p50": f"{percentile(delays, 0.5)} ms" if delays else "n/a",
        "Latency p90": f"{percentile(delays, 0.9)} ms" if delays else "n/a",
        "Input tokens": _tokens(rows, "input_tokens"),
        "Output tokens": _tokens(rows, "output_tokens"),
        "Total cost": money([Decimal(r["cost_usd"]) for r in rows if r["cost_usd"]], len(rows)),
    }


def _table(header: list[str], body: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(row) + " |" for row in [header, ["---"] * len(header), *body]]


def summarise(rows: list[dict], answers: list[dict], profile: dict, models: list[str], repeat: int,
              run_id: str) -> str:
    provider = rows[0]["provider"]
    by_model = {m: [r for r in rows if r["requested_model"] == m] for m in models}
    metrics = {m: _metrics(by_model[m], answers, repeat) for m in models}

    warnings = []
    unvalidated = sum(a["labelled_by"] == "unvalidated" for a in answers)
    if unvalidated:
        warnings.append(f"{unvalidated} of {len(answers)} labels are unvalidated (not confirmed by a "
                        "competency lead): agreement cannot be used to judge SC-006.")
    if any(profile["questions"][a["question_id"] - 1]["text"].startswith("PLACEHOLDER") for a in answers):
        warnings.append("The questions are placeholders, not a competency lead's questions.")
    if provider == "fake":
        warnings.append("Stand-in evaluator: these results say nothing about any real model.")

    setup = f"Provider {provider}; {len(answers)} answers, {repeat} repeat(s), one call at a time, no retries."
    lines = [f"# LLM comparison {run_id}", "", setup, ""]
    lines += [f"- **Warning**: {w}" for w in warnings]
    lines += ["", *_table(["Model", *models], [[name, *(metrics[m][name] for m in models)]
                                                for name in metrics[models[0]]])]
    note = ("Failed and invalid calls count against agreement. Latency covers successful calls only. "
            "Costs are estimates from `pricing.yaml`.")
    lines += ["", note, "", "## By answer", ""]
    lines += _table(["Answer", "Expected", *models], [
        [a["id"], a["expected_assessment"],
         *(", ".join(r["output_assessment"] or r["outcome"] for r in by_model[m] if r["input_id"] == a["id"])
           for m in models)]
        for a in answers
    ])
    return "\n".join(lines) + "\n"


def parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m app.evaluation.compare", description=__doc__)
    parser.add_argument("--kind", required=True, choices=("llm", "stt", "tts"))
    parser.add_argument("--models", required=True, help="comma-separated model IDs")
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--out", type=Path, default=Path("docs/comparison-results"),
                        help="relative paths start at the repository root")
    parser.add_argument("--answers", type=Path, default=ANSWERS)
    parser.add_argument("--yes", action="store_true", help="make the calls")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None, *, settings: Settings | None = None,
         llm_factory=create_llm) -> int:
    args = parse(argv)  # exits 2 itself on bad arguments

    def refuse(message: str) -> int:
        print(message, file=sys.stderr)
        return 2

    if args.kind != "llm":
        return refuse(f"--kind {args.kind} is not implemented yet.")
    models = list(dict.fromkeys(m.strip() for m in args.models.split(",") if m.strip()))
    if not models or args.repeat < 1:
        return refuse("Give at least one model and a --repeat of 1 or more.")
    try:
        settings = settings or Settings()
        profile = load_profile()
        answers = load_answers(args.answers, profile)
    except ValidationError as exc:
        names = ", ".join(str(e["loc"][0]).upper() if e["loc"] else e["msg"] for e in exc.errors())
        return refuse(f"Missing or invalid settings: {names}")
    except (OSError, ValueError, yaml.YAMLError) as exc:
        return refuse(str(exc))

    print(estimate(settings.llm_provider, models, len(answers) * args.repeat))
    if not args.yes:
        print("Nothing was called. Add --yes to run.")
        return 0

    out = args.out if args.out.is_absolute() else REPO / args.out
    out.mkdir(parents=True, exist_ok=True)
    run_id = f"{datetime.now(UTC):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:4]}"
    llms = {m: llm_factory(settings, m) for m in models}
    path = out / f"llm-{run_id}.csv"
    rows = asyncio.run(run(settings.llm_provider, llms, answers, profile, args.repeat, run_id, path))
    report = path.with_suffix(".md")
    report.write_text(summarise(rows, answers, profile, models, args.repeat, run_id), encoding="utf-8")
    print(f"Results: {path}\nSummary: {report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
