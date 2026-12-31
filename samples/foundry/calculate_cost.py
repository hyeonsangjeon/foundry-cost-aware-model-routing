"""Work out what one reply cost from its token counts and a rate card.

    python samples/foundry/calculate_cost.py
    python samples/foundry/calculate_cost.py --direct gpt-5.6-terra \\
        --card samples/pricing/foundry-ext-router.yaml
"""

from __future__ import annotations

import os
from decimal import Decimal
from pathlib import Path

from foundry_client import ROOT, Reply, ask, connect, load_task, options

from router.foundry_live import normalize_model_name
from router.rate_card import CostBreakdown, RateCardV2

CARD = ROOT / "samples" / "pricing" / "foundry-ext-router-2026-08-15.yaml"


# --8<-- [start:price]
def price(reply: Reply, card: RateCardV2, *, router: bool) -> CostBreakdown:
    model = normalize_model_name(reply.model)  # gpt-5.4-2026-03-05 -> gpt-5.4
    # The card has the long-prompt rates of gpt-5.4, gpt-5.5 and the gpt-5.6 models, so a
    # short prompt to one of them really costs about a third less.
    return card.composite_cost(
        reply.tokens,
        pricing_key=card.resolve_pricing_key(model),
        include_router_markup=router,  # Model Router adds a fee on input tokens
    )


def cost_of(reply: Reply, card: RateCardV2, *, router: bool) -> Decimal | None:
    """Dollars for one reply, or None when the card has no rate for its model."""
    breakdown = price(reply, card, router=router)
    return breakdown.total_usd if breakdown.priced else None
# --8<-- [end:price]


def main() -> None:
    parser = options(__doc__)
    parser.add_argument(
        "--router",
        default=os.environ.get("AZURE_AI_FOUNDRY_MODEL_ROUTER") or "model-router",
        help="router deployment to call (default: %(default)s)",
    )
    parser.add_argument("--direct", help="call this model deployment instead of the router")
    parser.add_argument("--card", type=Path, default=CARD, help="a version 2 rate card")
    args = parser.parse_args()

    card = RateCardV2.from_yaml(args.card)
    reply = ask(connect(args.live), args.direct or args.router, load_task("span-gaps"))
    breakdown = price(reply, card, router=not args.direct)
    print("answered:", reply.model)
    print("tokens:  ", reply.tokens)
    if not breakdown.priced:
        print(f"cost:     unknown, because the card is missing a rate for {reply.model}")
        return
    print(f"router:   ${breakdown.router_markup_usd:.6f}")
    print(f"model:    ${breakdown.total_usd - breakdown.router_markup_usd:.6f}")
    print(f"total:    ${breakdown.total_usd:.6f}")


if __name__ == "__main__":
    main()
