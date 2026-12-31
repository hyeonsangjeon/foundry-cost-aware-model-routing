# Route a chat request to a local model

The proxy takes requests from an OpenAI Chat Completions client, sends them to a local model first, and tells you in the response headers which model answered. This page starts with a simulated request, which needs no model. After that it connects the proxy to Ollama with the `local-offline-only` preset, which contains only local models.

## Test without a model or key

After [installing the CLI](install.md), run:

```bash
cost-router proxy --smoke
```

The output should include `proxy smoke PASS` and `measured=false`. The test starts temporary servers on your machine, runs the three cases below, verifies the request ledger and shuts the servers down.

1. The first model returns a usable answer.
2. The first reply isn't valid JSON, so the next model answers.
3. The budget is too small for the next attempt, so the proxy returns HTTP `429` without calling the simulated cloud model.

`cost-router proxy --smoke --json` shows the `selected_model` for each request that succeeded. With the default preset those are `qwen2.5-coder:7b` and `gpt-4.1-mini`, and both replies are simulated. `python scripts/smoke_proxy.py` checks all three presets.

## Connect to Ollama

For this step you need Ollama running at `http://127.0.0.1:11434/v1`, and `ollama list` should show both `qwen2.5-coder:7b` and `qwen2.5-coder:14b`. Keep both model addresses on localhost so that your prompts stay on the machine.

Start the proxy in one terminal. The `--ledger` option records each request to a file.

```bash
cost-router proxy --preset local-offline-only --port 8787 \
  --ledger proxy-ledger.jsonl
```

Once the proxy has printed its address, send a request from another terminal. With `model: auto`, the proxy tries the models in the order the preset lists them.

=== "curl"

    ```bash
    curl -i http://127.0.0.1:8787/v1/chat/completions \
      -H 'Content-Type: application/json' \
      -d '{
        "model": "auto",
        "messages": [{"role": "user", "content": "Return 2 + 2 as JSON with key answer."}],
        "response_format": {"type": "json_object"},
        "stream": false
      }'
    ```

=== "Python"

    Install the OpenAI SDK in the client environment with `python -m pip install openai`. The SDK expects a key, so the code passes a placeholder. Client retries are turned off so that the attempt count shows only what the proxy did.

    ```python
    from openai import OpenAI

    client = OpenAI(
        base_url="http://127.0.0.1:8787/v1",
        api_key="local-no-key-needed",
        max_retries=0,
    )
    reply = client.chat.completions.with_raw_response.create(
        model="auto",
        messages=[{"role": "user", "content": "Return 2 + 2 as JSON with key answer."}],
        response_format={"type": "json_object"},
        stream=False,
    )
    print(reply.headers["X-Cost-Router-Selected-Model"])
    print(reply.headers["X-Cost-Router-Attempts"])
    print(reply.parse().choices[0].message.content)
    ```

If the first model passes, you get HTTP `200` with headers like these:

```text
X-Cost-Router-Selected-Model: qwen2.5-coder:7b
X-Cost-Router-Selected-Tier: local-fast
X-Cost-Router-Attempts: 1
X-Cost-Router-Escalated: false
X-Cost-Router-Measured: true
```

If the second model answers, the headers show `qwen2.5-coder:14b`, `local-strong` and two attempts. `Measured: true` means that the proxy is using real servers, and local servers count as real. It doesn't mean that a paid API was called. The rates for these local models are set to zero and leave out what your hardware costs.

## When the proxy tries the next model

With `auto`, the proxy goes to the next configured model after a connection error, a timeout, an HTTP status other than 2xx, a malformed response, or a blank answer with no tool call. If `response_format` is `json_object` or `json_schema`, invalid JSON has the same effect. The proxy checks only that the JSON parses. It doesn't compare the reply with your schema or check the answer, so `{"answer":5}` could pass in the example above.

| Response | What to do |
| --- | --- |
| `400 unsupported_stream` | Leave out `stream` or set it to `false`. The proxy needs the complete reply to check it. |
| `415 unsupported_media_type` | Send `Content-Type: application/json`. |
| `429 budget_gate_blocked` | Look at `/v1/budget`. The proxy didn't send the blocked attempt, but attempts before it may have cost money. |
| `503 all_tiers_failed` | No model returned an acceptable reply. Check the model names, server addresses and failure reasons. |

When you're done, stop the proxy with `Ctrl+C`. If you recorded a [request ledger](ledger.md), this command verifies it:

```bash
cost-router ledger proxy-verify --ledger proxy-ledger.jsonl
```

`status: PASS` means that the hash of every record matches, that each `previous_hash` points to the `record_hash` before it, and that recalculating the costs from the saved token counts and rates gives the same numbers. It doesn't check them against an invoice.

## Optional settings

??? warning "Use a cloud preset only if you're allowed to send the prompts out and pay for the calls"
    `cost-router proxy --list-presets` shows the models in each preset. If `OPENAI_API_KEY` is set in the proxy's environment, `ollama-to-frontier` (the default) and `mlx-to-frontier` (for Apple Silicon) **can send the prompt to the cloud**. Without that key, the proxy skips both cloud models.

    | Preset | First model | Next models, in order |
    | --- | --- | --- |
    | `local-offline-only` | Ollama 7B | Ollama 14B only |
    | `ollama-to-frontier` | `qwen2.5-coder:7b` | `gpt-4.1-mini`, then `gpt-5.4` |
    | `mlx-to-frontier` | `mlx-community/Qwen2.5-Coder-7B-Instruct-4bit` | `gpt-4.1-mini`, then `gpt-5.4` |

    Stop the local-only server and start one of these instead:

    ```bash
    cost-router proxy --preset ollama-to-frontier --budget-usd 5 --max-request-usd 0.50
    ```

    ```bash
    cost-router proxy --preset mlx-to-frontier --budget-usd 5 --max-request-usd 0.50
    ```

    Before each paid attempt, the proxy estimates the cost and checks it against two limits, one for everything spent since the proxy started and one for the single request. If the attempt doesn't fit, the proxy returns `429` (`budget_exceeded`) and doesn't send it. These limits apply only inside the proxy and put no cap on what the provider bills.

??? example "Check the server, model list and spending"
    ```bash
    curl -s http://127.0.0.1:8787/healthz
    curl -s http://127.0.0.1:8787/v1/models
    curl -s http://127.0.0.1:8787/v1/budget
    ```

    The first command returns the version, preset and budget. The second lists the aliases, the tiers (such as `local-strong`) and the model names without testing whether the models can be reached. The third shows how much has been spent, reserved and left, along with request counts.

    In the response headers, `X-Cost-Router-Attempts` leaves out any model the proxy skipped. `X-Cost-Router-Estimated-Cost-Usd` is based on the usage reported for every attempt, including replies the proxy rejected. `X-Cost-Router-Remaining-Budget-Usd` shows what is left of the budget, or `unlimited`. `X-Cost-Router-Ledger-Hash` appears only when `--ledger` saved a record.

??? info "Change addresses, models or client authentication"
    Add `_BASE_URL` or `_MODEL` to a prefix below to get the name of the environment variable. For example, `COST_ROUTER_OLLAMA_MODEL` changes the first model in `ollama-to-frontier`. It has no effect on `local-offline-only`.

    | Prefix | Default address |
    | --- | --- |
    | `COST_ROUTER_LOCAL_FAST`, `COST_ROUTER_LOCAL_STRONG` | `http://127.0.0.1:11434/v1` |
    | `COST_ROUTER_OLLAMA` | `http://127.0.0.1:11434/v1` |
    | `COST_ROUTER_MLX` | `http://127.0.0.1:8080/v1` |
    | `COST_ROUTER_TIER2`, `COST_ROUTER_FRONTIER` | `https://api.openai.com/v1` |

    Keep credentials in environment variables and out of the preset YAML. By default the proxy listens only on `127.0.0.1` and checks the `Host` and `Origin` headers of each request. It refuses redirects from the model servers.

    To accept connections from other machines, set the address to listen on with `--host` and add both `--allow-remote-host` and `--auth-token-env COST_ROUTER_PROXY_TOKEN`. The variable has to contain a token. With client authentication on, send that proxy token as `Authorization: Bearer <token>` on `/v1/` requests, or use it as the SDK's `api_key`. Don't use your cloud key for this.

## Building it with the Foundry API {#foundry-api}

`--preset` also takes the path of a YAML file. With the sample below, the proxy tries Ollama first. When that request fails or the reply isn't usable, as described above, it goes on to a model deployment on Azure AI Foundry. As with the other cloud presets, prompts can then leave your machine, and those calls are billed.

```yaml title="samples/foundry/local_then_foundry.yaml"
--8<-- "samples/foundry/local_then_foundry.yaml:targets"
```

```bash
# Tests the preset with simulated servers (free, needs no model or key)
cost-router proxy --smoke --preset samples/foundry/local_then_foundry.yaml

# Starts the proxy (requests the local model can't answer go to Azure and are billed)
export AZURE_AI_FOUNDRY_ENDPOINT='https://<resource>.openai.azure.com'
export AZURE_AI_FOUNDRY_API_KEY='<key>'
cost-router proxy --preset samples/foundry/local_then_foundry.yaml
```

```text title="First lines from the first command"
proxy smoke PASS (preset=local-then-foundry, measured=false)
  1. local tier-1 hit       : HTTP 200  tier=local-ollama  escalated=False  frontier_calls=0  cost=$0.00
  2. tier-1 -> escalation   : HTTP 200  tier=foundry  escalated=True  frontier_calls=1  cost=$0.0003
```

In the second request, the first model's reply wasn't valid JSON, so the proxy went on to the `foundry` tier. The simulated servers make up the replies and token counts, so the cost is only an example.

The proxy doesn't read `.env`, so set both variables in the shell that starts it. If either one is missing, the proxy prints `skipped` on the `foundry` line when it starts, and it sends nothing to Azure. With both set, every request the local model can't answer goes to Azure. If Ollama isn't running, that means every request.

The proxy sends the key in an `api-key` header and can't use a Microsoft Entra ID token. If key authentication is turned off on your resource, as [Prepare Foundry access](foundry-setup.md) recommends, this preset can't call it.

The file sets the proxy's budget to $5 in total and $0.50 per request. You can change those limits with `--budget-usd` and `--max-request-usd`. Add `max_completion_tokens` to your requests, because without an output limit the budget check assumes 1,024 output tokens and a real reply can be longer. Don't use `max_tokens` for this, because GPT-5 deployments reject it. Apart from that, the Python client above works as it is.

The full file is [`local_then_foundry.yaml`](https://github.com/hyeonsangjeon/foundry-cost-aware-model-routing/blob/main/samples/foundry/local_then_foundry.yaml). The Python samples in [Foundry API sample code](foundry-samples.md) call Foundry directly and sign in with Entra ID.
