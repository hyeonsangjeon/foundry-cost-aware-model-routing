"""Reserve the most each request could cost, and stop before the budget is crossed.

    python samples/foundry/budget_limit.py
    python samples/foundry/budget_limit.py --budget 1.00
    python samples/foundry/budget_limit.py --live --router model-router-cost --budget 0.50

This is a limit in our own code and doesn't cap the Azure invoice. It only counts the calls
made here, at the rates on our card, and the router can pick a model that isn't on the card.
Grok's reasoning doesn't count toward the output limit, but the reservation uses the most
expensive rate on the card, which leaves plenty of room for it.
"""

from __future__ import annotations

import os
from decimal import Decimal

from calculate_cost import CARD, cost_of
from foundry_client import connect, load_task, options
from openai import APIConnectionError, AzureOpenAI
from timeout_and_retry import ask_with_retry

from router.rate_card import RateCardV2, conservative_input_token_ceiling
from router.spend_gate import SpendLedger

TASK_IDS = [
    "span-gaps", "shard-key", "clamp-reading", "trim-silence", "running-parity", "weekday-label",
]


# --8<-- [start:reserve]
def most_it_could_cost(messages: list, max_tokens: int, card: RateCardV2) -> Decimal:
    """We don't know yet which model will answer, so take the most expensive one on the card."""
    return max(
        card.reservation_cost(
            pricing_key=model,
            max_input_tokens=conservative_input_token_ceiling(messages),  # at most one per byte
            max_output_tokens=max_tokens,  # as if the reply used the whole limit
            include_router_markup=True,
        ).total_usd
        for model in card.rates
    )
# --8<-- [end:reserve]


# --8<-- [start:budget]
def run_within_budget(
    client: AzureOpenAI, router: str, task_ids: list[str], card: RateCardV2, ledger: SpendLedger
) -> None:
    max_tokens = 8192  # used for the reservation and sent with the request
    for task_id in task_ids:
        messages = load_task(task_id)
        most = most_it_could_cost(messages, max_tokens, card)
        reservation = ledger.reserve(most)
        if reservation is None:
            print(f"{task_id:15} not sent, because it could cost ${most:.4f}")
            break
        try:
            reply = ask_with_retry(client, router, messages, max_tokens)
            cost = cost_of(reply, card, router=True)
        except APIConnectionError:  # a read timeout is one of these
            cost = None
        if cost is None:
            ledger.settle_unreconciled(reservation)  # may be billed, so keep it all reserved
        else:
            ledger.settle_known(reservation, cost)
        shown = "unknown" if cost is None else f"${cost:.4f}"
        print(f"{task_id:15} reserved ${most:.4f}, cost {shown}, ${ledger.remaining:.4f} left")
# --8<-- [end:budget]


def main() -> None:
    parser = options(__doc__)
    parser.add_argument(
        "--router",
        default=os.environ.get("AZURE_AI_FOUNDRY_MODEL_ROUTER") or "model-router",
        help="router deployment to call (default: %(default)s)",
    )
    parser.add_argument("--budget", default="0.40", help="in dollars (default: %(default)s)")
    args = parser.parse_args()
    ledger = SpendLedger.create(args.budget)  # keeps money as Decimal

    client = connect(args.live)
    print(f"Making up to {len(TASK_IDS)} calls to {args.router} with a budget of ${args.budget}.\n")
    run_within_budget(client, args.router, TASK_IDS, RateCardV2.from_yaml(CARD), ledger)
    print(f"\ncalculated cost  ${ledger.known_derived_total:.4f}")
    print(f"still reserved   ${ledger.unreconciled_exposure:.4f} for calls with no known cost")
    if not args.live:
        print("\nThe costs use token counts made up by the offline stand-in.")


if __name__ == "__main__":
    main()
