"""Run one task in five ways and compare what each way cost and how long it took.

    python samples/foundry/compare_approaches.py
    python samples/foundry/compare_approaches.py --task toll-schedule

The first four are the approaches from experiment 08. Experiment 10 recorded Model Router next
to three of them. Every approach sends its own requests, so a task takes up to nine calls, and
three of them can go to the same deployment. If its rate limit is too low for that, Azure
answers with HTTP 429 and the sample stops.
"""

from __future__ import annotations

import os
from decimal import Decimal

from calculate_cost import CARD, cost_of
from call_in_parallel import call_in_parallel, dollars
from foundry_client import connect, options
from openai import AzureOpenAI
from try_in_order import CANDIDATES, try_in_order

from router.rate_card import RateCardV2


# --8<-- [start:approaches]
def run_all(client: AzureOpenAI, task_id: str, candidates: list[str], router: str) -> dict:
    """The calls each approach made. With one deployment, try_in_order makes one call."""
    return {
        "cheapest only": try_in_order(client, task_id, candidates[:1]),
        "premium only": try_in_order(client, task_id, candidates[-1:]),
        "all in parallel": call_in_parallel(client, task_id, candidates),
        "try in order": try_in_order(client, task_id, candidates),
        "Model Router": try_in_order(client, task_id, [router]),
    }


def cost_and_wait(approach: str, calls: list, card: RateCardV2) -> tuple[Decimal | None, float]:
    """Both count every call, including the ones whose answer we didn't use."""
    costs = [cost_of(reply, card, router=approach == "Model Router") for reply, _ in calls]
    cost = None if None in costs else sum(costs)  # no total if one cost is unknown
    seconds = [reply.seconds for reply, _ in calls]
    wait = max(seconds) if approach == "all in parallel" else sum(seconds)
    return cost, wait
# --8<-- [end:approaches]


def main() -> None:
    parser = options(__doc__)
    parser.add_argument("--task", default="apportion-remainder", help="one of the 24 coding tasks")
    parser.add_argument(
        "--candidates", default=",".join(CANDIDATES), help="model deployments, cheapest first"
    )
    parser.add_argument(
        "--router",
        default=os.environ.get("AZURE_AI_FOUNDRY_MODEL_ROUTER") or "model-router",
        help="router deployment to call (default: %(default)s)",
    )
    args = parser.parse_args()
    candidates = args.candidates.split(",")

    client = connect(args.live)
    print(f"Making up to {2 * len(candidates) + 3} calls.\n")
    results = run_all(client, args.task, candidates, args.router)
    card = RateCardV2.from_yaml(CARD)
    print(f"{'approach':16} {'passed':7} {'all calls':10} {'wait':>8}  deployments called")
    for approach, calls in results.items():
        cost, wait = cost_and_wait(approach, calls, card)
        passed = "yes" if any(ok for _, ok in calls) else "no"
        called = ", ".join(reply.deployment for reply, _ in calls)
        if approach == "Model Router":
            called += f" ({calls[0][0].model} answered)"
        print(f"{approach:16} {passed:7} {dollars(cost):10} {wait:6.2f} s  {called}")

    print("\nIn parallel the wait is the slowest call. In order it is the sum of the calls.")
    if args.live:
        print("\nThe rate card has the long-prompt rates of gpt-5.4, gpt-5.5 and gpt-5.6.")
        print("Short prompts like these cost about a third less on those models.")
    else:
        print("The answers, token counts and waits come from the offline stand-in, not from Azure.")


if __name__ == "__main__":
    main()
