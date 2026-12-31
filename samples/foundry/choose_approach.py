"""Try the candidates in order or call them all at once, depending on the task's value.

    python samples/foundry/choose_approach.py
    python samples/foundry/choose_approach.py --threshold 0.5

This is the rule behind experiments 05 and 06. A task whose value reaches the threshold goes
to every candidate at the same time. The others go through the candidates in order.
"""

from __future__ import annotations

from calculate_cost import CARD, cost_of
from call_in_parallel import call_in_parallel, cheapest_pass, dollars
from foundry_client import Reply, coding_tasks, connect, options
from openai import AzureOpenAI
from try_in_order import CANDIDATES, try_in_order

from router.budget import task_value
from router.rate_card import RateCardV2


# --8<-- [start:choose]
def answer(
    client: AzureOpenAI, task: dict, candidates: list[str], threshold: float = 0.75
) -> list[tuple[Reply, bool]]:
    """Every reply we paid for and whether it passed."""
    value = task_value(task)  # easy is 0.25, medium 0.55 and hard 0.85
    if len(candidates) > 1 and value >= threshold:
        return call_in_parallel(client, task["id"], candidates)
    return try_in_order(client, task["id"], candidates)
# --8<-- [end:choose]


def main() -> None:
    tasks = coding_tasks()
    parser = options(__doc__)
    parser.add_argument(
        "--task", default="braid-channels", choices=tasks, metavar="TASK",
        help="one of the 24 coding tasks",
    )
    parser.add_argument(
        "--candidates", default=",".join(CANDIDATES), help="model deployments, cheapest first"
    )
    parser.add_argument(
        "--threshold", type=float, default=0.75, help="call every candidate from this value up"
    )
    args = parser.parse_args()
    task, candidates = tasks[args.task], args.candidates.split(",")

    client = connect(args.live)
    print(f"Making up to {len(candidates)} calls.\n")
    print(f"value:     {task_value(task)} ({task['difficulty']})")
    print(f"threshold: {args.threshold}\n")

    card = RateCardV2.from_yaml(CARD)
    answers = answer(client, task, candidates, args.threshold)
    kept = cheapest_pass(answers, card)
    costs = [cost_of(reply, card, router=False) for reply, _ in answers]
    for (reply, passed), cost in zip(answers, costs, strict=True):
        note = "  kept" if reply is kept else ""
        print(f"{reply.deployment:14} {'passed' if passed else 'failed':7} {dollars(cost)}{note}")
    total = "unknown, because one has no rate" if None in costs else dollars(sum(costs))
    print(f"\n{'1 call' if len(costs) == 1 else f'all {len(costs)} calls':14} {total}")


if __name__ == "__main__":
    main()
