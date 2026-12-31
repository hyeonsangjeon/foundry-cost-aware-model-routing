"""Send one prompt to one router deployment in all three routing modes (preview).

    python samples/foundry/mode_per_request.py
    python samples/foundry/mode_per_request.py --live --deployment model-router

The experiments used a separate deployment for each mode. On the v1 address a request can also
carry its own mode, which overrides the one set on the deployment. We haven't used this in an
experiment. The guide from Microsoft:
https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router-routing-controls
"""

from __future__ import annotations

import os

from first_call_v1 import connect
from foundry_client import load_task, options
from openai import OpenAI
from openai.types.chat import ChatCompletion


# --8<-- [start:mode]
def ask_in_mode(client: OpenAI, deployment: str, messages: list, mode: str) -> ChatCompletion:
    return client.chat.completions.create(
        model=deployment,
        messages=messages,
        max_completion_tokens=8192,
        # Without this header, Model Router ignores routing_config.
        extra_headers={"Foundry-Features": "ModelRouterControls=V1Preview"},
        extra_body={
            "routing_config": {
                "mode": mode,  # cost, balanced or quality
                # The header also turns on session affinity, which can keep an earlier model.
                "session_affinity": {"strategy": "none"},
            }
        },
    )
# --8<-- [end:mode]


def main() -> None:
    parser = options(__doc__)
    parser.add_argument(
        "--deployment",
        default=os.environ.get("AZURE_AI_FOUNDRY_MODEL_ROUTER") or "model-router",
        help="router deployment to call (default: %(default)s)",
    )
    parser.add_argument("--task", default="toll-schedule", help="one of the 24 coding tasks")
    args = parser.parse_args()

    client = connect(args.live)
    print(f"Making 3 calls to {args.deployment}.\n")
    for mode in ("cost", "balanced", "quality"):
        response = ask_in_mode(client, args.deployment, load_task(args.task), mode)
        print(f"{mode:9} answered by {response.model}")


if __name__ == "__main__":
    main()
