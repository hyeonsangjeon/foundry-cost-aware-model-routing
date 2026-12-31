"""Send one prompt to three deployments at once and keep the cheapest answer that passes.

    python samples/foundry/call_in_parallel.py
    python samples/foundry/call_in_parallel.py --task toll-schedule \\
        --candidates gpt-5.4-nano,gpt-5.4-mini

Model Router picks one model for each request. To get an answer from three models you send
three requests, and you pay for all three even though you keep one answer.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from calculate_cost import CARD, cost_of
from foundry_client import Reply, ask, connect, load_task, options
from grade_code import grade
from openai import AzureOpenAI
from try_in_order import CANDIDATES

from router.rate_card import RateCardV2


# --8<-- [start:parallel]
def call_in_parallel(
    client: AzureOpenAI, task_id: str, candidates: list[str]
) -> list[tuple[Reply, bool]]:
    """Every reply and whether it passed, in the order of `candidates`."""
    messages = load_task(task_id)
    with ThreadPoolExecutor(max_workers=len(candidates)) as pool:
        replies = list(pool.map(lambda name: ask(client, name, messages), candidates))
    return [(reply, grade(task_id, reply.text).passed is True) for reply in replies]


def cheapest_pass(answers: list[tuple[Reply, bool]], card: RateCardV2) -> Reply | None:
    """The reply to keep, or None if no answer passed."""

    def cost(reply: Reply) -> Decimal:
        known = cost_of(reply, card, router=False)
        return Decimal("Infinity") if known is None else known  # no rate: goes last

    return min((reply for reply, passed in answers if passed), key=cost, default=None)
# --8<-- [end:parallel]


def dollars(cost: Decimal | None) -> str:
    return "no rate" if cost is None else f"${cost:.6f}"


def main() -> None:
    parser = options(__doc__)
    parser.add_argument("--task", default="braid-channels", help="one of the 24 coding tasks")
    parser.add_argument(
        "--candidates", default=",".join(CANDIDATES), help="model deployments to call"
    )
    args = parser.parse_args()
    candidates = args.candidates.split(",")

    client = connect(args.live)
    print(f"Making {len(candidates)} calls at the same time.\n")
    card = RateCardV2.from_yaml(CARD)
    answers = call_in_parallel(client, args.task, candidates)
    kept = cheapest_pass(answers, card)
    costs = [cost_of(reply, card, router=False) for reply, _ in answers]
    for (reply, passed), cost in zip(answers, costs, strict=True):
        note = "  kept" if reply is kept else ""
        print(f"{reply.deployment:14} {'passed' if passed else 'failed':7} {dollars(cost)}{note}")

    if kept is None:
        print("\nNo answer passed, so there is nothing to keep.")
    else:
        print(f"\nkept           {dollars(cost_of(kept, card, router=False))}")
    total = "unknown, because one has no rate" if None in costs else dollars(sum(costs))
    print(f"all {len(costs)} calls    {total}")


if __name__ == "__main__":
    main()
