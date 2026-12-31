"""Send one task with two output limits and check whether any code comes back.

    python samples/foundry/output_limit.py
    python samples/foundry/output_limit.py --live --deployment model-router-quality

On GPT models, max_completion_tokens covers the reasoning as well as the answer. In experiment
11 it was 2,048, and 15 of the 72 Quality replies spent all of it on reasoning and had no code.
The other 57 fit, so a live run can show code at both limits. Experiment 12 raised it to 8,192.
"""

from __future__ import annotations

from foundry_client import ask, connect, load_task, options
from grade_code import grade
from openai import AzureOpenAI


# --8<-- [start:limit]
def compare_limits(client: AzureOpenAI, deployment: str, task_id: str) -> None:
    for limit in (2048, 8192):
        # ask() sends this as max_completion_tokens.
        reply = ask(client, deployment, load_task(task_id), max_tokens=limit)
        has_code = grade(task_id, reply.text).passed is not None
        print(f"limit {limit}")
        print("  finish_reason:", reply.finish_reason)  # "length" means the limit ran out
        print("  reasoning:    ", reply.tokens["reasoning"], "tokens")
        print("  code to grade:", "yes" if has_code else "no")
# --8<-- [end:limit]


def main() -> None:
    parser = options(__doc__)
    parser.add_argument(
        "--deployment", default="model-router-quality",
        help="deployment to call (default: %(default)s)",
    )
    parser.add_argument("--task", default="span-gaps", help="one of the 24 coding tasks")
    args = parser.parse_args()

    client = connect(args.live)
    print(f"Making 2 calls to {args.deployment}.\n")
    compare_limits(client, args.deployment, args.task)
    if not args.live:
        print("\nThe answers and token counts come from the offline stand-in, not from Azure.")


if __name__ == "__main__":
    main()
