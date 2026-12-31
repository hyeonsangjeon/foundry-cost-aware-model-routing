"""Send the same request as first_call.py to the v1 address, which has no api-version.

    python samples/foundry/first_call_v1.py
    python samples/foundry/first_call_v1.py --live --deployment model-router-cost

The experiments didn't use this address. They used the older one with an api-version, as in
foundry_client.py. This file follows the current Microsoft docs:
https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router-apis

On this address, --deployment auto calls Model Router without a deployment (preview).
--live needs openai 1.106.0 or newer.
"""

from __future__ import annotations

import os

import offline_server
import openai
from foundry_client import announce, ask, load_task, options
from openai import OpenAI


# --8<-- [start:v1]
def connect_to_v1() -> OpenAI:
    """Use it like the other client: ask(connect_to_v1(), "model-router", messages)."""
    from azure.identity import DefaultAzureCredential, get_bearer_token_provider

    if tuple(map(int, openai.__version__.split(".")[:2])) < (1, 106):
        # An older SDK sends the text "<function ...>" instead of the token.
        raise SystemExit(f"This needs openai 1.106.0 or newer. You have {openai.__version__}.")
    return OpenAI(
        base_url=os.environ["AZURE_AI_FOUNDRY_ENDPOINT"].rstrip("/") + "/openai/v1/",
        # The SDK calls this before each request, so it never sends an expired token.
        api_key=get_bearer_token_provider(
            DefaultAzureCredential(), "https://ai.azure.com/.default"
        ),
        max_retries=0,
    )
# --8<-- [end:v1]


def connect(live: bool = False) -> OpenAI:
    """Return a client for your Foundry resource, or for the offline stand-in."""
    announce(live)
    if live:
        return connect_to_v1()
    return OpenAI(base_url=offline_server.start() + "/openai/v1/", api_key="offline", max_retries=0)


def main() -> None:
    parser = options(__doc__)
    parser.add_argument(
        "--deployment",
        default=os.environ.get("AZURE_AI_FOUNDRY_MODEL_ROUTER") or "model-router",
        help="router deployment to call (default: %(default)s)",
    )
    args = parser.parse_args()

    reply = ask(connect(args.live), args.deployment, load_task("span-gaps"))
    print("requested:", reply.deployment)
    print("answered: ", reply.model)
    print("tokens:   ", reply.tokens)


if __name__ == "__main__":
    main()
