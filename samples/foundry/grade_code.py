"""Run the code in a reply against the tests for that task.

    python samples/foundry/grade_code.py --task toll-schedule --deployment gpt-5.4-mini
"""

from __future__ import annotations

from foundry_client import ROOT, ask, connect, load_task, options

from router.benchmark_grader import ExecSignalsGrader, GradeVerdict

# --8<-- [start:grade]
# This runs the code from the reply on your machine, with your permissions. Use a container
# if you don't control the prompts.
grader = ExecSignalsGrader(ROOT / "benchmarks" / "original-coding", timeout=15)


def grade(task_id: str, text: str) -> GradeVerdict:
    """`passed` is True or False once the answer has been tested, and None if it was empty."""
    return grader(task_id, {}, model="", usage={}, content=text)
# --8<-- [end:grade]


def main() -> None:
    parser = options(__doc__)
    parser.add_argument("--deployment", default="gpt-5.4-nano")
    parser.add_argument("--task", default="span-gaps", help="one of the 24 coding tasks")
    args = parser.parse_args()

    reply = ask(connect(args.live), args.deployment, load_task(args.task))
    verdict = grade(args.task, reply.text)
    print("answered:", reply.model)
    print("passed:  ", verdict.passed)
    print("detail:  ", verdict.detail)


if __name__ == "__main__":
    main()
