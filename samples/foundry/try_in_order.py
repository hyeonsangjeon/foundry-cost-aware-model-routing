"""Try the cheapest deployment first and move on only when the answer fails its tests.

    python samples/foundry/try_in_order.py --task toll-schedule
    python samples/foundry/try_in_order.py --candidates gpt-5.4-nano,gpt-5.4-mini
"""

from __future__ import annotations

from calculate_cost import CARD, cost_of
from foundry_client import Reply, ask, connect, load_task, options
from grade_code import grade
from openai import AzureOpenAI

from router.rate_card import RateCardV2

CANDIDATES = ["gpt-5.4-nano", "gpt-5.4-mini", "gpt-5.4"]


# --8<-- [start:loop]
def try_in_order(
    client: AzureOpenAI, task_id: str, candidates: list[str]
) -> list[tuple[Reply, bool]]:
    """Every attempt we made, with the accepted one last if any passed."""
    attempts = []
    for deployment in candidates:
        reply = ask(client, deployment, load_task(task_id))
        passed = grade(task_id, reply.text).passed is True
        attempts.append((reply, passed))
        if passed:
            break
    return attempts
# --8<-- [end:loop]


def main() -> None:
    parser = options(__doc__)
    parser.add_argument("--task", default="braid-channels", help="one of the 24 coding tasks")
    parser.add_argument(
        "--candidates", default=",".join(CANDIDATES), help="model deployments, cheapest first"
    )
    args = parser.parse_args()
    candidates = args.candidates.split(",")

    client = connect(args.live)
    print(f"Making up to {len(candidates)} calls, one after another.\n")
    card = RateCardV2.from_yaml(CARD)
    attempts = try_in_order(client, args.task, candidates)
    costs = [cost_of(reply, card, router=False) for reply, _ in attempts]
    for (reply, passed), cost in zip(attempts, costs, strict=True):
        shown = "no rate" if cost is None else f"${cost:.6f}"
        print(f"{reply.deployment:14} {'passed' if passed else 'failed':7} {shown}")
    if None not in costs:
        print(f"\nall attempts   ${sum(costs):.6f}")


if __name__ == "__main__":
    main()
