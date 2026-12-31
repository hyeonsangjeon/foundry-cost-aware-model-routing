"""Send the same prompt three times and record how much of the input was cached.

    python samples/foundry/cache_tokens.py
    python samples/foundry/cache_tokens.py --live --deployments model-router-cost

A reply can say that 0 tokens were cached, or leave the count out. The experiments saved 0 for
both, so their logs can't tell the two apart. Here a missing count stays None.

Azure OpenAI models only cache prompts of 1,024 tokens or more, and this task is shorter, so
don't expect cached tokens from a GPT deployment:
https://learn.microsoft.com/azure/foundry/openai/how-to/prompt-caching
"""

from __future__ import annotations

from foundry_client import Reply, ask, connect, load_task, options
from openai import AzureOpenAI


# --8<-- [start:cache]
def cached_tokens(reply: Reply) -> int | None:
    """Input tokens that came from the cache, or None if the reply doesn't say."""
    details = reply.usage.prompt_tokens_details
    return None if details is None else details.cached_tokens


def repeat(client: AzureOpenAI, deployment: str, messages: list, times: int = 3) -> None:
    print(deployment)
    for number in range(1, times + 1):
        reply = ask(client, deployment, messages)
        cached = cached_tokens(reply)
        shown = "not reported" if cached is None else cached
        print(f"  {number}  {reply.model}  input {reply.usage.prompt_tokens}  cached {shown}")
# --8<-- [end:cache]


def main() -> None:
    parser = options(__doc__)
    parser.add_argument(
        "--deployments",
        default="model-router-cost,gpt-5.4",
        help="deployments to call, separated by commas (default: %(default)s)",
    )
    args = parser.parse_args()
    deployments = args.deployments.split(",")

    client = connect(args.live)
    print(f"Making {3 * len(deployments)} calls, 3 to each deployment.\n")
    for deployment in deployments:
        repeat(client, deployment, load_task("span-gaps"))
    if not args.live:
        print("\nThese token counts are made up by the offline stand-in. Azure didn't report them.")


if __name__ == "__main__":
    main()
