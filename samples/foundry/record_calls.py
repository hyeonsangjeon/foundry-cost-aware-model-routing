"""Save each call as one line of JSON, and check the file later without calling Azure.

    python samples/foundry/record_calls.py
    python samples/foundry/record_calls.py --live --out results/local/calls.jsonl
    python samples/foundry/record_calls.py --verify results/local/calls.jsonl

Experiment 10 checks its saved calls the same way. Each row holds a hash of its own contents
and the hash of the row before it, so a changed, moved or deleted row doesn't fit any more.
The cost is worked out again from the saved token counts and the rate card.

The check can't tell what Azure billed. It also can't see that rows are missing from the end,
so keep the last hash somewhere else if that matters to you.

Prompts and answers aren't saved. They can contain private code or data, and the check only
needs the model and the token counts.
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

from calculate_cost import CARD, cost_of
from foundry_client import Reply, ask, connect, load_task, options

from router.ledger.record import canonical_json, stable_hash
from router.rate_card import RateCardV2

TASKS = ["span-gaps", "clamp-reading", "running-parity"]


# --8<-- [start:record]
def record(path: Path, reply: Reply, card: RateCardV2, *, router: bool, measured: bool) -> None:
    """Add one row to the file and link it to the row before it."""
    rows = path.read_text("utf-8").splitlines() if path.exists() else []
    cost = cost_of(reply, card, router=router)
    row = {
        "captured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "deployment": reply.deployment,
        "router": router,  # a router adds a fee, so the check needs to know
        "model": reply.model,
        "tokens": reply.tokens,
        "cost_usd": None if cost is None else str(cost),  # null if the card has no rate
        "seconds": round(reply.seconds, 3),
        "measured": measured,  # false for the made-up offline replies
        "previous_hash": json.loads(rows[-1])["record_hash"] if rows else None,
    }
    row["record_hash"] = stable_hash(row)
    with path.open("a", encoding="utf-8") as file:
        file.write(canonical_json(row) + "\n")
# --8<-- [end:record]


# --8<-- [start:verify]
def verify(path: Path, card: RateCardV2) -> list[str]:
    """Everything that doesn't fit, with its row number. An empty list means the file is fine."""
    problems = []
    previous = None
    for number, line in enumerate(path.read_text("utf-8").splitlines(), start=1):
        row = json.loads(line)
        saved_hash = row.pop("record_hash")
        if stable_hash(row) != saved_hash:
            problems.append(f"row {number}: the contents don't match record_hash")
        if row["previous_hash"] != previous:
            problems.append(f"row {number}: previous_hash isn't the hash of the row before it")
        call = SimpleNamespace(**row)  # has the model and tokens, like a Reply
        cost = cost_of(call, card, router=row["router"])
        if row["cost_usd"] != (None if cost is None else str(cost)):
            problems.append(f"row {number}: cost_usd should be {cost}")
        previous = saved_hash
    return problems if previous else ["there are no rows to check"]
# --8<-- [end:verify]


def check(path: Path, card: RateCardV2) -> int:
    problems = verify(path, card)
    if problems:
        print("\n".join(problems))
        return 1
    rows = path.read_text("utf-8").splitlines()
    print(f"{len(rows)} rows checked. Every hash, link and cost fits.")
    print("last hash:", json.loads(rows[-1])["record_hash"])
    return 0


def main() -> int:
    parser = options(__doc__)
    parser.add_argument(
        "--deployment",
        default=os.environ.get("AZURE_AI_FOUNDRY_MODEL_ROUTER") or "model-router",
        help="router deployment to call (default: %(default)s)",
    )
    parser.add_argument("--out", type=Path, help="add the calls to this file")
    parser.add_argument("--verify", type=Path, help="only check this file, without any calls")
    args = parser.parse_args()
    if args.live and not args.out:
        parser.error("--live needs --out, so that the calls you pay for are saved")

    card = RateCardV2.from_yaml(CARD)
    if args.verify:
        return check(args.verify, card)

    with tempfile.TemporaryDirectory() as folder:
        path = args.out or Path(folder, "calls.jsonl")
        path.parent.mkdir(parents=True, exist_ok=True)
        client = connect(args.live)
        print(f"Making {len(TASKS)} calls to {args.deployment}.")
        for task in TASKS:
            reply = ask(client, args.deployment, load_task(task))
            record(path, reply, card, router=True, measured=args.live)
        result = check(path, card)

        if not args.out:
            text = path.read_text("utf-8")
            cost = json.loads(text.splitlines()[1])["cost_usd"]
            print(f"\nThe same rows, with the cost in row 2 changed from {cost} to 0.000001:")
            changed = Path(folder, "changed.jsonl")
            changed.write_text(text.replace(cost, "0.000001"), "utf-8")
            check(changed, card)
    return result


if __name__ == "__main__":
    raise SystemExit(main())
