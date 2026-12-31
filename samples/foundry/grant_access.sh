#!/usr/bin/env bash
# Give the signed-in user the role that lets them call the models on one Foundry resource.
#
#   az login
#   export RG='<resource-group>' ACCOUNT='<resource>'
#   bash samples/foundry/grant_access.sh                        # print the request
#   bash samples/foundry/grant_access.sh --apply                # send it
#   bash samples/foundry/grant_access.sh '<object-id>' --apply  # for someone else
#
# Without --apply it only looks up the two IDs. For a managed identity, pass its object ID
# and set PRINCIPAL_TYPE=ServicePrincipal. You need permission to assign roles, for
# example as an Owner of the resource. Contributor isn't enough.
#
# It gives the role we used in the experiments. For the v1 address, which first_call_v1.py
# and mode_per_request.py call, Microsoft asks for Foundry User. Its name is changing, so
# use the ID: ROLE=53ca6127-db72-4b80-b1b0-d745d6d5456d bash samples/foundry/grant_access.sh
set -euo pipefail

: "${RG:?set RG to your resource group}"
: "${ACCOUNT:?set ACCOUNT to the name of your Foundry resource}"
PRINCIPAL_TYPE=${PRINCIPAL_TYPE:-User}
ROLE=${ROLE:-Cognitive Services OpenAI User}

apply=no
PRINCIPAL_ID=
for arg in "$@"; do
  case "$arg" in
    --apply) apply=yes ;;
    -*) echo "usage: bash $0 [object-id] [--apply]" >&2; exit 2 ;;
    *) PRINCIPAL_ID=$arg ;;
  esac
done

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

# --8<-- [start:grant]
RESOURCE_ID=$(az cognitiveservices account show \
  --resource-group "$RG" --name "$ACCOUNT" --query id --output tsv)

if [ -z "$PRINCIPAL_ID" ]; then
  PRINCIPAL_ID=$(az ad signed-in-user show --query id --output tsv)
fi

# `run` prints the command and sends it only with --apply.
run az role assignment create \
  --role "$ROLE" \
  --assignee-object-id "$PRINCIPAL_ID" \
  --assignee-principal-type "$PRINCIPAL_TYPE" \
  --scope "$RESOURCE_ID"
# --8<-- [end:grant]

if [ "$apply" = yes ]; then
  echo "Done. Wait a few minutes, then check it:"
  echo "python samples/foundry/check_access.py --live --resource-id $RESOURCE_ID"
else
  echo "Nothing was changed. Add --apply to send this request."
fi
