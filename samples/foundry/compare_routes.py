"""Send the same tasks through the four routes of experiments 11-13 and compare them.

    python samples/foundry/compare_routes.py
    python samples/foundry/compare_routes.py --tasks 2 --repeats 3

`--tasks 24 --repeats 3` makes 288 attempts, as many as each of the experiments. This sample
has no budget and saves nothing. For a paid run with a budget and a saved record, use
`cost-router benchmark run`.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator

from calculate_cost import CARD, cost_of
from foundry_client import coding_tasks, connect, load_task, options
from grade_code import grade
from openai import APIError, AzureOpenAI
from timeout_and_retry import ask_with_retry

from router.rate_card import RateCardV2

# --8<-- [start:routes]
# The experiments used one router deployment for each routing mode and sent every route the
# same requests. If your deployments have other names, change them here.
ROUTES = {
    "router-cost": "model-router-cost",  # mode: cost
    "router-balanced": "model-router",  # mode: balanced, the default
    "router-quality": "model-router-quality",  # mode: quality
    "direct-premium": "gpt-5.6-sol",  # one model, called without a router
}
# --8<-- [end:routes]


# --8<-- [start:loop]
def run(client: AzureOpenAI, tasks: list[str], repeats: int, card: RateCardV2) -> Iterator[dict]:
    """Every attempt, in the order of the experiments: task, then repeat, then route."""
    for task in tasks:
        for repeat in range(1, repeats + 1):
            for route, deployment in ROUTES.items():
                attempt = {
                    "task": task, "repeat": repeat, "route": route,
                    "model": None, "passed": None, "cost": None,
                }
                try:
                    reply = ask_with_retry(client, deployment, load_task(task))
                except APIError as error:  # a timeout, for example, doesn't stop the run
                    attempt["error"] = type(error).__name__
                else:
                    attempt["model"] = reply.model
                    attempt["passed"] = grade(task, reply.text).passed  # None if it was empty
                    attempt["cost"] = cost_of(reply, card, router=route != "direct-premium")
                yield attempt


def tasks_passed(attempts: list[dict], repeats: int) -> int:
    """A task passes when more than half of its repeats pass, such as two out of three."""
    passes = Counter(attempt["task"] for attempt in attempts if attempt["passed"])
    return sum(count * 2 > repeats for count in passes.values())
# --8<-- [end:loop]


def describe(attempt: dict) -> str:
    result = "passed" if attempt["passed"] else "failed"
    if attempt["passed"] is None:
        result = f"not graded ({attempt.get('error', 'empty answer')})"
    return f"{attempt['task']} #{attempt['repeat']} {attempt['route']}: {result}"


def total_cost(attempts: list[dict]) -> str:
    """The cost of every reply. If one of them has no rate, there is no total."""
    costs = [attempt["cost"] for attempt in attempts if attempt["model"]]
    if not costs:
        return "no reply"
    return "no rate" if None in costs else f"${sum(costs):.6f}"


def table_row(route: str, attempts: list[dict], repeats: int) -> str:
    passed = f"{tasks_passed(attempts, repeats)}/{len(attempts) // repeats}"
    graded = f"{sum(attempt['passed'] is not None for attempt in attempts)}/{len(attempts)}"
    models = Counter(attempt["model"] or "no reply" for attempt in attempts)
    answered = ", ".join(f"{model} {count}" for model, count in models.most_common())
    return f"{route:16} {passed:13} {graded:7} {total_cost(attempts):10} {answered}"


def main() -> None:
    parser = options(__doc__)
    parser.add_argument("--tasks", type=int, default=1, metavar="N", help="first N of the 24 tasks")
    parser.add_argument("--repeats", type=int, default=1, metavar="N", help="send each one N times")
    args = parser.parse_args()
    if min(args.tasks, args.repeats) < 1:
        parser.error("--tasks and --repeats have to be 1 or more")
    tasks = list(coding_tasks())[: args.tasks]

    client = connect(args.live)
    per_route = len(tasks) * args.repeats
    total = per_route * len(ROUTES)
    print(f"Making {total} calls, {per_route} on each route.\n")
    attempts = []
    for attempt in run(client, tasks, args.repeats, RateCardV2.from_yaml(CARD)):
        attempts.append(attempt)
        print(f"{len(attempts)}/{total} {describe(attempt)}", flush=True)

    print(f"\n{'route':16} {'tasks passed':13} {'graded':7} {'cost':10} models that answered")
    for route in ROUTES:
        print(table_row(route, [a for a in attempts if a["route"] == route], args.repeats))
    unpriced = {a["model"] for a in attempts if a["model"] and a["cost"] is None}
    if unpriced:
        print(f"\nThis rate card can't price every reply from {', '.join(sorted(unpriced))}.")
    if any(a["model"] is None for a in attempts):
        print("\nThe costs leave out requests that got no reply. Azure may still bill those.")
    if args.live:
        print("\nThe rate card has the long-prompt rates of gpt-5.4, gpt-5.5 and gpt-5.6.")
        print("Short prompts like these cost about a third less on those models.")
    else:
        print("\nThe answers and token counts come from the offline stand-in, not from Azure.")


if __name__ == "__main__":
    main()
