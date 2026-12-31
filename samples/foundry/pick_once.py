"""Pick one deployment from the task's difficulty, then call only that one.

    python samples/foundry/pick_once.py
    python samples/foundry/pick_once.py --task toll-schedule \\
        --candidates gpt-5.4-nano,gpt-5.4-mini

This is the rule from experiment 07. It is a simple rule of our own and not how Model Router
works. Model Router is a trained model that reads the prompt, while this rule only looks at
the difficulty written in tasks.jsonl.
"""

from __future__ import annotations

from calculate_cost import CARD, cost_of
from foundry_client import Reply, ask, coding_tasks, connect, load_task, options
from grade_code import grade
from openai import AzureOpenAI
from try_in_order import CANDIDATES

from router.budget import task_value
from router.rate_card import RateCardV2


# --8<-- [start:pick]
def pick(task: dict, candidates: list[str]) -> str:
    """One deployment for this task. `candidates` go from cheapest to most expensive."""
    value = task_value(task)  # easy is 0.25, medium 0.55 and hard 0.85
    position = min(int(value * len(candidates)), len(candidates) - 1)
    return candidates[position]


def pick_and_call(client: AzureOpenAI, task: dict, candidates: list[str]) -> tuple[Reply, bool]:
    """The reply and whether it passed. If it failed, there is no second attempt."""
    reply = ask(client, pick(task, candidates), load_task(task["id"]))
    return reply, grade(task["id"], reply.text).passed is True
# --8<-- [end:pick]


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
    args = parser.parse_args()
    task, candidates = tasks[args.task], args.candidates.split(",")

    client = connect(args.live)
    print(f"difficulty: {task['difficulty']}")
    print(f"value:      {task_value(task)}")
    print(f"picked:     {pick(task, candidates)} from {', '.join(candidates)}\n")

    reply, passed = pick_and_call(client, task, candidates)
    cost = cost_of(reply, RateCardV2.from_yaml(CARD), router=False)
    print(f"answered:   {reply.model}")
    print(f"result:     {'passed' if passed else 'failed, and there is no second attempt'}")
    print(f"cost:       {'no rate' if cost is None else f'${cost:.6f}'}")


if __name__ == "__main__":
    main()
