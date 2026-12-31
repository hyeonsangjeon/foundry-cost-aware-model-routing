"""Send one request to Model Router and see which model answered.

    python samples/foundry/first_call.py
    python samples/foundry/first_call.py --prompt "Write slugify(title) in Python."
    python samples/foundry/first_call.py --live --deployment model-router-cost
"""

from __future__ import annotations

import os

from foundry_client import ask, connect, load_task, options


def main() -> None:
    parser = options(__doc__)
    parser.add_argument(
        "--deployment",
        default=os.environ.get("AZURE_AI_FOUNDRY_MODEL_ROUTER") or "model-router",
        help="router deployment to call (default: %(default)s)",
    )
    parser.add_argument("--task", default="span-gaps", help="one of the 24 coding tasks")
    parser.add_argument("--prompt", help="send your own text instead of a task")
    args = parser.parse_args()

    client = connect(args.live)
    # --8<-- [start:call]
    messages = [{"role": "user", "content": args.prompt}] if args.prompt else load_task(args.task)
    reply = ask(client, args.deployment, messages)

    print("requested:", reply.deployment)
    print("answered: ", reply.model)
    print("tokens:   ", reply.tokens)
    # --8<-- [end:call]
    print(f"time:      {reply.seconds:.1f} s\n")
    print(reply.text)


if __name__ == "__main__":
    main()
