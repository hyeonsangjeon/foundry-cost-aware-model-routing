"""Check that you can sign in and reach your Foundry resource, without sending a prompt.

    python samples/foundry/check_access.py
    python samples/foundry/check_access.py --live
    python samples/foundry/check_access.py --live --resource-id '<resource-id>'

--live checks the resource in your .env file. --resource-id also reads the routing mode of
each deployment on it. These requests only read settings, so they're free.

To check a whole run plan, use `cost-router doctor --config <plan> --check-identity`. It
makes the same checks and compares the deployments with what the plan expects.
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from http.client import HTTPException
from pathlib import Path

import offline_server

from router.doctor import live_routing_mode
from router.foundry_live import load_dotenv_file

MANAGEMENT = "https://management.azure.com"
PROBLEMS = {
    False: "access:  no. Run grant_access.sh and wait a few minutes. If you already have the\n"
    "role, check the network settings of the resource.",
    None: "access:  unknown. Check AZURE_AI_FOUNDRY_ENDPOINT in .env.",
}


# --8<-- [start:check]
def sign_in(scope: str = "https://cognitiveservices.azure.com/.default") -> str:
    from azure.identity import DefaultAzureCredential

    return DefaultAzureCredential().get_token(scope).token


def get(url: str, token: str) -> tuple[int, dict]:
    try:
        request = urllib.request.Request(url)
        request.add_unredirected_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, {}
    except (OSError, ValueError, HTTPException):
        return 0, {}  # no reply, or not the address of a Foundry resource


def has_access(endpoint: str, token: str) -> bool | None:
    """True for 200, False for 401 or 403 (no role, or a network rule), None for the rest."""
    status, _ = get(f"{endpoint.rstrip('/')}/openai/models?api-version=2024-10-21", token)
    return {200: True, 401: False, 403: False}.get(status)
# --8<-- [end:check]


def print_routing_modes(resource_id: str, token: str) -> None:
    url = f"{MANAGEMENT}/{resource_id.strip('/')}/deployments?api-version=2026-07-15-preview"
    while url:
        status, page = get(url, token)
        if status != 200:
            raise SystemExit(f"Couldn't read the deployments (HTTP status {status}).")
        for deployment in page["value"]:
            settings = deployment["properties"]
            model = settings["model"]
            # A router without a `routing` block uses the default mode, Balanced.
            mode = live_routing_mode(settings) if model["name"] == "model-router" else "-"
            print(f"{deployment['name']:22} {model['name']:14} {model['version']:12} {mode}")
        url = page.get("nextLink")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--live", action="store_true", help="check your own resource (free)")
    parser.add_argument(
        "--resource-id", help="also read the routing modes (grant_access.sh prints this ID)"
    )
    args = parser.parse_args()
    if args.resource_id and not args.live:
        parser.error("--resource-id needs --live")

    if args.live:
        from azure.core.exceptions import ClientAuthenticationError

        print("Reading settings from Azure. No prompt is sent and nothing is billed.\n")
        load_dotenv_file()
        endpoint = os.environ.get("AZURE_AI_FOUNDRY_ENDPOINT")
        if not endpoint:
            raise SystemExit(f"Put AZURE_AI_FOUNDRY_ENDPOINT in {Path('.env').resolve()} first.")
        try:
            token = sign_in()
        except ClientAuthenticationError:
            raise SystemExit("sign-in: failed. Run `az login` and try again.") from None
        print("sign-in: ok")
    else:
        print("Offline replies. Nothing is sent to Azure (measured=false).\n")
        endpoint, token = offline_server.start(), "offline"

    access = has_access(endpoint, token)
    if not access:
        raise SystemExit(PROBLEMS[access])
    print("access:  ok")
    if args.resource_id:
        print()
        print_routing_modes(args.resource_id, sign_in(f"{MANAGEMENT}/.default"))


if __name__ == "__main__":
    main()
