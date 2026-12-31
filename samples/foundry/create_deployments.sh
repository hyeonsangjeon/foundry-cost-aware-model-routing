#!/usr/bin/env bash
# Create the deployments the samples call: Model Router in Cost, Balanced and Quality mode,
# and four models to call directly. Experiments 11-13 used the routers and gpt-5.6-sol.
#
#   az login
#   export RG='<resource-group>' ACCOUNT='<resource>'
#   bash samples/foundry/create_deployments.sh            # print the requests
#   bash samples/foundry/create_deployments.sh --apply    # send them
#
# Without --apply it only looks up the resource ID. With --apply it replaces the settings
# of any deployment that already has one of these names. The output contains your
# subscription ID, so don't publish it.
#
# CAPACITY sets the limit of each deployment in units of 1,000 tokens a minute (default
# 60, which is 60,000 tokens). Raise it before a benchmark, or if you get HTTP 429.
set -euo pipefail

: "${RG:?set RG to your resource group}"
: "${ACCOUNT:?set ACCOUNT to the name of your Foundry resource}"
CAPACITY=${CAPACITY:-60}

apply=no
case "$*" in
  "") ;;
  --apply) apply=yes ;;
  *) echo "usage: bash $0 [--apply]" >&2; exit 2 ;;
esac

# Print a command so that it can be pasted into a shell. Run it only with --apply.
run() {
  local word line=
  for word in "$@"; do
    case "$word" in
      *[!A-Za-z0-9_./:=-]*) line="$line '$word'" ;;
      *) line="$line $word" ;;
    esac
  done
  printf '%s\n\n' "${line# }"
  if [ "$apply" = yes ]; then "$@"; fi
}

RESOURCE_ID=$(az cognitiveservices account show \
  --resource-group "$RG" --name "$ACCOUNT" --query id --output tsv)

# --8<-- [start:router]
API_VERSION=2025-10-01-preview  # the version Microsoft's docs use to set a routing mode

# `run` prints a command and sends it only with --apply.
wait_for() {  # deployment name
  # Azure takes one deployment change at a time, and the commands don't wait for it to finish.
  run az resource wait --created --ids "$RESOURCE_ID/deployments/$1" \
    --api-version "$API_VERSION" --interval 5
}

create_router() {  # deployment name, routing mode
  run az rest --method put \
    --url "https://management.azure.com$RESOURCE_ID/deployments/$1?api-version=$API_VERSION" \
    --body "$(cat <<JSON
{
  "sku": {"name": "GlobalStandard", "capacity": $CAPACITY},
  "properties": {
    "model": {"format": "OpenAI", "name": "model-router", "version": "2025-11-18"},
    "routing": {"mode": "$2"}
  }
}
JSON
)"
  wait_for "$1"
}

create_router model-router-cost cost
create_router model-router balanced
create_router model-router-quality quality
# --8<-- [end:router]

# --8<-- [start:direct]
# These have no routing mode, so the regular command works.
create_model() {  # model name, model version
  run az cognitiveservices account deployment create \
    --resource-group "$RG" --name "$ACCOUNT" --deployment-name "$1" \
    --model-format OpenAI --model-name "$1" --model-version "$2" \
    --sku-name GlobalStandard --sku-capacity "$CAPACITY"
  wait_for "$1"
}

create_model gpt-5.4-nano 2026-03-17  # the candidates in try_in_order.py and others
create_model gpt-5.4-mini 2026-03-17
create_model gpt-5.4 2026-03-05
create_model gpt-5.6-sol 2026-07-09   # called directly in experiments 11-13
# --8<-- [end:direct]

if [ "$apply" = yes ]; then
  echo "Done. Next: bash samples/foundry/grant_access.sh"
else
  echo "Nothing was changed. Add --apply to send these requests."
fi
