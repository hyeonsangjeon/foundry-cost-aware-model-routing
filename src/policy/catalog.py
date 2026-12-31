"""Human-readable descriptions for the generic placeholder model tiers.

The routing policy references models by generic placeholder identifiers
(``mini-fast``, ``deep-reasoner``, …) rather than any real vendor or product
name. This module attaches a short, capability-based description to each tier so
a reviewer can understand *what a placeholder stands for* in a cost-aware routing
setup — a lightweight high-volume tier, a deliberate reasoning tier, and so on —
without introducing any real model name.

Every string here is an illustrative, vendor-neutral role description, not a
claim about a specific product. ``describe_model`` degrades gracefully for
identifiers that are not in the catalog so custom policies never break.
"""

from __future__ import annotations

MODEL_CATALOG: dict[str, dict[str, str]] = {
    "mini-fast": {
        "tier": "Lightweight",
        "reasoning": "minimal",
        "role": (
            "The cheapest model and the quickest to respond. It takes the simple, "
            "frequent work that doesn't need much reasoning, such as short code "
            "generation and quick validation."
        ),
    },
    "swift-coder": {
        "tier": "Efficient coder",
        "reasoning": "light",
        "role": (
            "A low-cost model tuned for code. Straightforward code generation and "
            "small edits go here before a more expensive model is tried."
        ),
    },
    "balanced-pro": {
        "tier": "Balanced",
        "reasoning": "moderate",
        "role": (
            "A general-purpose model in the middle of the price range, used when the "
            "lightweight model isn't reliable enough."
        ),
    },
    "deep-reasoner": {
        "tier": "Reasoning",
        "reasoning": "high",
        "role": (
            "A more expensive model that reasons through several steps. It takes hard "
            "planning and repository patches, where a correct answer matters more than "
            "the price."
        ),
    },
    "premium-max": {
        "tier": "Premium frontier",
        "reasoning": "maximum",
        "role": (
            "The most capable and most expensive model, kept for the hardest tasks "
            "that are worth the extra cost."
        ),
    },
}

_FALLBACK = {
    "tier": "Custom",
    "reasoning": "unspecified",
    "role": "Custom policy tier — no catalog description available for this identifier.",
}


def describe_model(model: str) -> dict[str, str]:
    """Return ``{tier, reasoning, role}`` for a placeholder model identifier.

    Unknown identifiers get a neutral fallback so custom policies still render.
    """

    entry = MODEL_CATALOG.get(model)
    if entry is None:
        return {"model": model, **_FALLBACK}
    return {"model": model, **entry}
