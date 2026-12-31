"""Connect to Azure AI Foundry and send one request, the way experiments 11-13 did.

The other samples in this folder import these functions. By default they get their
answers from offline_server.py on your own machine, so nothing goes to Azure and
nothing is billed. With --live they call the deployments in your .env file, and those
calls cost money.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path

import offline_server
from openai import AzureOpenAI, NotFoundError, Timeout
from openai.types import CompletionUsage

from router.foundry_live import load_dotenv_file

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "benchmarks" / "original-coding" / "tasks.jsonl"


# --8<-- [start:connect]
def connect_to_azure(read_timeout: float = 180) -> AzureOpenAI:
    from azure.identity import DefaultAzureCredential, get_bearer_token_provider

    token_provider = get_bearer_token_provider(
        DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"
    )
    token_provider()  # sign in now, so that it doesn't add to the time of the first reply
    return AzureOpenAI(
        azure_endpoint=os.environ["AZURE_AI_FOUNDRY_ENDPOINT"],
        api_version="2024-10-21",
        azure_ad_token_provider=token_provider,
        timeout=Timeout(connect=10, read=read_timeout, write=30, pool=10),
        max_retries=0,
    )
# --8<-- [end:connect]


def announce(live: bool) -> None:
    """Say where the requests go, and stop if --live has no address to call."""
    if not live:
        print("Offline replies. Nothing is sent to Azure (measured=false).\n")
    elif os.environ.get("AZURE_AI_FOUNDRY_ENDPOINT"):
        print("Calling Azure. These requests are billed.\n")
    else:
        raise SystemExit(f"Put AZURE_AI_FOUNDRY_ENDPOINT in {Path('.env').resolve()} first.")


def connect(live: bool = False, read_timeout: float = 180) -> AzureOpenAI:
    """Return a client for your Foundry resource, or for the offline stand-in."""
    announce(live)
    if live:
        from azure.core.exceptions import ClientAuthenticationError

        try:
            return connect_to_azure(read_timeout)
        except ClientAuthenticationError:
            raise SystemExit("Sign-in failed. Run `az login` and try again.") from None
    return AzureOpenAI(
        azure_endpoint=offline_server.start(),
        api_version="2024-10-21",
        api_key="offline",
        timeout=Timeout(connect=10, read=read_timeout, write=30, pool=10),
        max_retries=0,
    )


@dataclass(frozen=True)
class Reply:
    deployment: str  # the deployment we called
    model: str  # the model that answered
    text: str
    finish_reason: str
    usage: CompletionUsage
    seconds: float

    # --8<-- [start:tokens]
    @property
    def tokens(self) -> dict[str, int]:
        """Token counts as the rate card needs them. `output` leaves out reasoning."""
        prompt, completion = self.usage.prompt_tokens, self.usage.completion_tokens
        details = self.usage.prompt_tokens_details
        cached = (details.cached_tokens if details else 0) or 0
        details = self.usage.completion_tokens_details
        reasoning = (details.reasoning_tokens if details else 0) or 0

        # GPT models include reasoning in completion_tokens. Grok reports it on top.
        on_top = reasoning > completion or self.usage.total_tokens > prompt + completion
        return {
            "input": prompt,
            "cached": min(cached, prompt),
            "output": completion if on_top else completion - reasoning,
            "reasoning": reasoning,
        }
    # --8<-- [end:tokens]


# --8<-- [start:ask]
def ask(client: AzureOpenAI, deployment: str, messages: list, max_tokens: int = 8192) -> Reply:
    started = time.perf_counter()
    try:
        response = client.chat.completions.create(
            model=deployment,
            messages=messages,
            max_completion_tokens=max_tokens,
        )
    except NotFoundError as error:
        error.add_note(f"Check that the resource has a deployment called {deployment!r}.")
        raise
    choice = response.choices[0]
    return Reply(
        deployment=deployment,
        model=response.model,
        text=choice.message.content or "",
        finish_reason=choice.finish_reason,
        usage=response.usage,
        seconds=time.perf_counter() - started,
    )
# --8<-- [end:ask]


def coding_tasks() -> dict[str, dict]:
    """The 24 coding tasks from experiments 11-13, by ID."""
    lines = TASKS.read_text(encoding="utf-8").splitlines()
    return {task["id"]: task for task in map(json.loads, lines)}


def load_task(task_id: str) -> list[dict[str, str]]:
    """The messages to send for one coding task."""
    tasks = coding_tasks()
    if task_id not in tasks:
        raise SystemExit(f"There is no task called {task_id!r}. Use one of {', '.join(tasks)}.")
    task = tasks[task_id]
    return [
        {"role": "system", "content": task["system_prompt"]},
        {"role": "user", "content": task["user_prompt"]},
    ]


def options(description: str) -> argparse.ArgumentParser:
    """Command-line options every sample shares. --live reads .env from the current folder."""
    load_dotenv_file()
    parser = argparse.ArgumentParser(description=description.split("\n\n")[0])
    parser.add_argument(
        "--live", action="store_true", help="call your Azure deployments (billed)"
    )
    return parser
