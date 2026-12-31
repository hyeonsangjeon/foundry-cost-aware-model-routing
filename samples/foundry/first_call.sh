#!/usr/bin/env bash
# Send the same request as first_call.py with curl and see which model answered.
#
#   bash samples/foundry/first_call.sh
#   bash samples/foundry/first_call.sh --live --deployment model-router-cost
#
# Without --live, offline_server.py answers on your own machine and nothing is billed. With
# --live, run `az login` and set AZURE_AI_FOUNDRY_ENDPOINT first. This script doesn't read
# .env, but you can load it into your shell: set -a; . ./.env; set +a
#
# It needs curl, and python3 to write and read the JSON.
set -euo pipefail

here=$(dirname "$0")
deployment=${AZURE_AI_FOUNDRY_MODEL_ROUTER:-model-router}
live=no
port=0  # for the stand-in; 0 means any free port
while [ $# -gt 0 ]; do
  case "$1" in
    --live) live=yes ;;
    --deployment) deployment=$2; shift ;;
    --port) port=$2; shift ;;
    *) echo "usage: bash $0 [--live] [--deployment NAME] [--port PORT]" >&2; exit 2 ;;
  esac
  shift
done

# The request body: the deployment name and one of the 24 coding tasks.
body=$(python3 -c '
import json, sys
deployment, tasks = sys.argv[1:]
for line in open(tasks, encoding="utf-8"):
    task = json.loads(line)
    if task["id"] == "span-gaps":
        print(json.dumps({
            "model": deployment,
            "messages": [
                {"role": "system", "content": task["system_prompt"]},
                {"role": "user", "content": task["user_prompt"]},
            ],
            "max_completion_tokens": 8192,
        }))
' "$deployment" "$here/../../benchmarks/original-coding/tasks.jsonl")

if [ "$live" = yes ]; then
  : "${AZURE_AI_FOUNDRY_ENDPOINT:?set it to https://<resource>.openai.azure.com}"
  echo "Calling Azure. This request is billed."
  # --8<-- [start:curl]
  # Leave out the slash at the end of the address, if there is one.
  endpoint=${AZURE_AI_FOUNDRY_ENDPOINT%/}
  token=$(az account get-access-token --resource https://cognitiveservices.azure.com \
    --query accessToken -o tsv)

  # $body is {"model": "model-router", "messages": [...], "max_completion_tokens": 8192}
  reply=$(curl --silent --show-error \
    "$endpoint/openai/deployments/$deployment/chat/completions?api-version=2024-10-21" \
    -H "Authorization: Bearer $token" \
    -H "Content-Type: application/json" \
    -d "$body")
  # --8<-- [end:curl]
else
  echo "Offline replies. Nothing is sent to Azure (measured=false)."
  # Find a free port, or stop here if the one from --port is taken.
  port=$(python3 -c '
import socket, sys
print(socket.create_server(("127.0.0.1", int(sys.argv[1]))).getsockname()[1])' "$port")
  python3 "$here/offline_server.py" --port "$port" >/dev/null &
  server=$!
  trap 'kill "$server"' EXIT
  endpoint=http://127.0.0.1:$port
  # The stand-in needs a moment to start, so try again when the connection is refused.
  reply=$(curl --silent --retry 5 --retry-delay 1 --retry-connrefused --noproxy 127.0.0.1 \
    "$endpoint/openai/deployments/$deployment/chat/completions?api-version=2024-10-21" \
    -H "api-key: offline" \
    -H "Content-Type: application/json" \
    -d "$body")
fi

echo
echo "requested: $deployment"
python3 -c '
import json, sys
reply = json.load(sys.stdin)
if "model" not in reply:  # an error, such as DeploymentNotFound
    sys.exit(json.dumps(reply, indent=2))
print("answered: ", reply["model"])
print("usage:    ", json.dumps(reply["usage"]))
' <<< "$reply"
