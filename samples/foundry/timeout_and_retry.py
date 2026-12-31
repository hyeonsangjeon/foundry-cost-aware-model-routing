"""Set how long to wait for an answer, and decide which failed requests to send again.

    python samples/foundry/timeout_and_retry.py
    python samples/foundry/timeout_and_retry.py --live --deployment model-router-cost

HTTP 429 and 5xx are sent again after 0.5 s, 1 s, 2 s and so on, up to 30 s. Everything else
is raised. That includes a read timeout, because Azure may still finish the request and bill
it. By default the SDK would resend it up to twice, so foundry_client.py sets max_retries=0.

If Azure asks for a longer wait in the retry-after-ms header, this waits that long, but
gives up when it's over two minutes. The experiments didn't read that header.
"""

from __future__ import annotations

import os
import time

from foundry_client import Reply, ask, connect, load_task, options
from openai import APIStatusError, APITimeoutError, AzureOpenAI


# --8<-- [start:retry]
def ask_with_retry(
    client: AzureOpenAI, deployment: str, messages: list, max_tokens: int = 8192,
    max_retries: int = 4, sleep=time.sleep,
) -> Reply:
    for attempt in range(1, max_retries + 2):
        try:
            return ask(client, deployment, messages, max_tokens)
        except APITimeoutError:
            # Azure may still finish this request and bill it, so don't send another one.
            # Code that retries every APIConnectionError would, because this is a subclass.
            raise
        except APIStatusError as error:
            busy = error.status_code == 429 or error.status_code >= 500
            asked = float(error.response.headers.get("retry-after-ms", 0)) / 1000
            if not busy or attempt > max_retries or asked > 120:
                raise
            wait = max(asked, min(0.5 * 2 ** (attempt - 1), 30))
            print(f"HTTP {error.status_code}, sending it again in {wait:g} s")
            sleep(wait)
# --8<-- [end:retry]


def show(client: AzureOpenAI, deployment: str, max_retries: int) -> None:
    print(f"Making 1 call to {deployment}, with up to {max_retries} retries.")
    try:
        reply = ask_with_retry(client, deployment, load_task("span-gaps"), max_retries=max_retries)
    except APITimeoutError:
        print("No answer within the read timeout. It may still be billed, so we don't resend it.")
    else:
        print(f"{reply.model} answered in {reply.seconds:.1f} s")


def main() -> None:
    parser = options(__doc__)
    parser.add_argument(
        "--deployment",
        default=os.environ.get("AZURE_AI_FOUNDRY_MODEL_ROUTER") or "model-router",
        help="deployment to call with --live (default: %(default)s)",
    )
    parser.add_argument(
        "--read-timeout", type=float, default=180,
        help="seconds to wait for an answer (default: %(default)s)",
    )
    parser.add_argument(
        "--max-retries", type=int, default=4, help="after a 429 or 5xx (default: %(default)s)"
    )
    args = parser.parse_args()

    client = connect(args.live, args.read_timeout)
    if args.live:
        show(client, args.deployment, args.max_retries)
        return
    show(client, "offline-busy", args.max_retries)  # says HTTP 429 once
    print()
    # offline-slow takes a second to answer, so 0.3 s is too short.
    show(client.with_options(timeout=0.3), "offline-slow", args.max_retries)


if __name__ == "__main__":
    main()
