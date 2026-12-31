"""The samples that choose between models follow the same rules as ``src/router``.

Replies come from samples/foundry/offline_server.py or from the small fakes below, so nothing
leaves this machine. The fakes cover what the stand-in never does, such as a timeout followed
by a good answer, or a reply from a model without a rate.
"""

from __future__ import annotations

import json
import random
import re
import sys
from itertools import product
from pathlib import Path
from threading import Barrier
from types import SimpleNamespace

import pytest

openai = pytest.importorskip("openai")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "samples" / "foundry"))

import call_in_parallel  # noqa: E402
import compare_approaches  # noqa: E402
import compare_routes  # noqa: E402
import offline_server  # noqa: E402
import try_in_order  # noqa: E402
from calculate_cost import CARD, cost_of  # noqa: E402
from foundry_client import TASKS, Reply  # noqa: E402
from openai.types import CompletionUsage  # noqa: E402
from pick_once import pick  # noqa: E402

from policy import Candidate  # noqa: E402
from router.baseline import single_call_pick  # noqa: E402
from router.benchmark_grader import GradeVerdict  # noqa: E402
from router.measure import AttemptResult, MeasureCandidate, run_measure  # noqa: E402
from router.pricing_engine import V2PricingEngine  # noqa: E402
from router.rate_card import RateCardV2  # noqa: E402
from router.select import compare_select  # noqa: E402

NANO, MINI, LARGE = CANDIDATES = try_in_order.CANDIDATES


@pytest.fixture(scope="module")
def card() -> RateCardV2:
    return RateCardV2.from_yaml(CARD)


@pytest.fixture
def output(monkeypatch, capsys, tmp_path):
    """Run a sample's main() with these options and return what it printed."""
    monkeypatch.chdir(tmp_path)  # main() loads .env from the current folder

    def run(sample, *options: str) -> str:
        monkeypatch.setattr(sys, "argv", ["sample", *options])
        sample.main()
        return capsys.readouterr().out

    return run


def ladder(names: list[str]) -> tuple[Candidate, ...]:
    return tuple(Candidate(model=name, prior_pass=0.5, prior_usd_resolved=1.0) for name in names)


def reply(deployment: str, outcome: str = "good", model: str = MINI, seconds: float = 1) -> Reply:
    if outcome == "timeout":
        raise openai.APITimeoutError(request=SimpleNamespace(headers={}))
    model = "not-on-the-card" if outcome == "no rate" else model
    text = "" if outcome == "empty" else outcome
    usage = CompletionUsage(prompt_tokens=1000, completion_tokens=500, total_tokens=1500)
    return Reply(deployment, model, text, "stop", usage, seconds)


def grade(task_id: str, text: str) -> GradeVerdict:
    """The outcome is the text of the reply. An empty one can't be graded."""
    passed = text != "bad" if text else None
    return GradeVerdict(passed, output_sha256="sha256:0" if text else None)


@pytest.mark.parametrize("count", [1, 2, 3, 5])
def test_pick_takes_the_same_position_as_the_router(count: int) -> None:
    tasks = [json.loads(line) for line in TASKS.read_text("utf-8").splitlines()]
    edges = [{"value": value} for value in (-1, 0, 1 / 3, 0.5, 2 / 3, 0.999, 1, 2)]
    names = [f"model-{position}" for position in range(count)]
    assert len(tasks) == 24
    for task in [*tasks, *edges]:
        assert pick(task, names) == single_call_pick(task, ladder(names)).model, task


def test_parallel_requests_are_out_at_the_same_time(monkeypatch) -> None:
    all_sent = Barrier(3)

    def ask(client: object, deployment: str, messages: list) -> Reply:
        all_sent.wait(timeout=10)  # raises unless three requests are waiting together
        return reply(deployment)

    monkeypatch.setattr(call_in_parallel, "ask", ask)
    monkeypatch.setattr(call_in_parallel, "grade", grade)
    answers = call_in_parallel.call_in_parallel(None, "span-gaps", CANDIDATES)
    assert [answer.deployment for answer, _ in answers] == CANDIDATES


@pytest.mark.parametrize("passes", list(product([True, False], repeat=3)))
def test_parallel_keeps_what_the_router_would_select(card: RateCardV2, passes) -> None:
    signals = {name: {"tests": ok} for name, ok in zip(CANDIDATES, passes, strict=True)}
    selected = compare_select(ladder(CANDIDATES), signals)
    answers = [(reply(name, model=name), signals[name]["tests"]) for name in CANDIDATES]
    for listed in (answers, answers[::-1]):  # the cost decides, not the place in the list
        kept = call_in_parallel.cheapest_pass(listed, card)
        assert (kept.deployment if kept else None) == (
            selected.chosen_model if selected.accepted else None
        )


def test_parallel_adds_up_every_call(output) -> None:
    kept = output(call_in_parallel)
    nano, mini, large, kept_cost, total = map(float, re.findall(r"\$([\d.]+)", kept))
    assert kept_cost == mini
    assert total == pytest.approx(nano + mini + large, abs=2e-6)  # each one was rounded

    none = output(call_in_parallel, "--task", "toll-schedule", "--candidates", f"{NANO},{MINI}")
    nano, mini, total = map(float, re.findall(r"\$([\d.]+)", none))
    assert "No answer passed" in none
    assert total == pytest.approx(nano + mini, abs=2e-6)


def test_parallel_never_treats_a_missing_rate_as_free(output, monkeypatch) -> None:
    monkeypatch.setattr(offline_server, "DIRECT", [LARGE, "not-on-the-card"])
    printed = output(call_in_parallel, "--candidates", f"not-on-the-card,{LARGE}")
    assert re.search(r"^not-on-the-card +passed +no rate$", printed, re.M)
    assert re.search(rf"^{LARGE} +passed +\$[\d.]+  kept$", printed, re.M)
    assert re.search(r"^all 2 calls +unknown", printed, re.M)


def test_approaches_count_the_cost_and_wait_of_every_call(monkeypatch, card: RateCardV2) -> None:
    seconds = {NANO: 1, MINI: 2, LARGE: 4, "model-router": 8}

    def ask(client: object, deployment: str, messages: list) -> Reply:
        outcome = "bad" if deployment == NANO else "good"
        model = LARGE if deployment == "model-router" else deployment
        return reply(deployment, outcome, model, seconds[deployment])

    for sample in (try_in_order, call_in_parallel):
        monkeypatch.setattr(sample, "ask", ask)
        monkeypatch.setattr(sample, "grade", grade)
    results = compare_approaches.run_all(None, "span-gaps", CANDIDATES, "model-router")

    nano, mini, large = (cost_of(reply(n, model=n), card, router=False) for n in CANDIDATES)
    routing_fee = card.router_input_markup * 1000 / 1_000_000  # 1,000 input tokens
    counted = {name: compare_approaches.cost_and_wait(name, calls, card)
               for name, calls in results.items()}
    assert counted == {
        "cheapest only": (nano, 1),
        "premium only": (large, 4),
        "all in parallel": (nano + mini + large, 4),
        "try in order": (nano + mini, 1 + 2),
        "Model Router": (large + routing_fee, 8),
    }


@pytest.mark.parametrize("repeats", [1, 2, 3])
def test_routes_are_run_and_counted_like_the_experiments(
    monkeypatch, tmp_path, card: RateCardV2, repeats: int
) -> None:
    """Give the sample and the runner behind the experiments the same outcomes."""
    tasks = [f"task-{number}" for number in range(6)]
    outcomes = random.Random(repeats).choices(
        ["good", "bad", "empty", "timeout", "no rate"], weights=[12, 4, 2, 2, 1],
        k=len(tasks) * repeats * len(compare_routes.ROUTES),
    )
    ours: list[tuple[str, str]] = []
    theirs: list[tuple[str, str]] = []

    def ask(client: object, deployment: str, task: str) -> Reply:
        ours.append((task, deployment))
        return reply(deployment, outcomes[len(ours) - 1])

    class Experiment:
        def attempt(self, *, deployment: str, provider: str, task: dict) -> AttemptResult:
            theirs.append((task["task_id"], deployment))
            try:
                answer = reply(deployment, outcomes[len(theirs) - 1])
            except openai.APITimeoutError:
                return AttemptResult(http_status=408)
            return AttemptResult(200, answer.model, answer.tokens, content=answer.text)

    monkeypatch.setattr(compare_routes, "ask_with_retry", ask)
    monkeypatch.setattr(compare_routes, "load_task", lambda task: task)
    monkeypatch.setattr(compare_routes, "grade", grade)
    attempts = list(compare_routes.run(None, tasks, repeats, card))
    summary = run_measure(
        {task: {"task_id": task} for task in tasks},
        [MeasureCandidate(route, deployment, router=route != "direct-premium")
         for route, deployment in compare_routes.ROUTES.items()],
        client=Experiment(), pricing=V2PricingEngine(card), exp_id="routes", run_dir=tmp_path,
        n=repeats, grader=lambda task_id, task, model, usage, content: grade(task_id, content),
    ).summary

    assert ours == theirs
    graded = [attempt for attempt in attempts if attempt["passed"] is not None]
    assert len(graded) == summary["grading"]["graded_cells"]
    for route in compare_routes.ROUTES:
        mine = [attempt for attempt in attempts if attempt["route"] == route]
        quality = summary["quality"]["by_candidate"][route]
        assert compare_routes.tasks_passed(mine, repeats) == quality["tasks_passed"]
        cost = summary["cost"]["by_candidate"][route]
        total = f"${cost['total_usd']:.6f}" if cost["cost_complete"] else "no rate"
        assert compare_routes.total_cost(mine) == total


def test_routes_table_after_timeouts_empty_answers_and_a_missing_rate(
    monkeypatch, capsys, output
) -> None:
    outcomes = {
        "model-router-cost": ["good", "timeout", "good"],
        "model-router": ["good", "no rate", "bad"],
        "model-router-quality": ["empty", "good", "empty"],
        "gpt-5.6-sol": ["timeout", "timeout", "timeout"],
    }
    before: list[str] = []

    def ask(client: object, deployment: str, messages: list) -> Reply:
        before.append(capsys.readouterr().out)
        return reply(deployment, outcomes[deployment].pop(0))

    monkeypatch.setattr(compare_routes, "ask_with_retry", ask)
    monkeypatch.setattr(compare_routes, "grade", grade)
    printed = output(compare_routes, "--repeats", "3")

    assert "Making 12 calls" in before[0] and len(before) == 12
    rows = [" ".join(line.split()) for line in printed.splitlines()
            if line.startswith(tuple(compare_routes.ROUTES))]
    assert rows == [
        "router-cost 1/1 2/3 $0.006280 gpt-5.4-mini 2, no reply 1",
        "router-balanced 1/1 3/3 no rate gpt-5.4-mini 2, not-on-the-card 1",
        "router-quality 0/1 1/3 $0.009420 gpt-5.4-mini 3",
        "direct-premium 0/1 0/3 no reply no reply 3",
    ]
    assert "can't price every reply from not-on-the-card" in printed
    assert "leave out requests that got no reply" in printed
