# Route a chat request to a local model

Point an OpenAI Chat Completions client at the proxy, then check the response headers to see which model answered. Start with a simulated request. For real local inference, use the **`local-offline-only`** preset so the proxy has no cloud tier.

## Test without a model or key

After [installing the CLI](install.md), run:

```bash
cost-router proxy --smoke
```

Look for `proxy smoke PASS` and `measured=false`. The test starts temporary servers on your machine, checks three outcomes and verifies the request ledger before shutting down:

1. The first model returns a usable answer.
2. The first reply is invalid JSON, so the next model answers.
3. A tight budget blocks the next attempt with HTTP `429`. The simulated cloud call count stays unchanged.

`cost-router proxy --smoke --json` shows `selected_model` for each success. With the default preset, the names are `qwen2.5-coder:7b` and `gpt-4.1-mini`. Both responses are simulated. `python scripts/smoke_proxy.py` checks all three presets.

## Connect to Ollama

For this step, have Ollama running at `http://127.0.0.1:11434/v1`. Check `ollama list` for both `qwen2.5-coder:7b` and `qwen2.5-coder:14b`. Keep both model addresses on localhost.

In one terminal, start the proxy and record requests:

```bash
cost-router proxy --preset local-offline-only --port 8787 \
  --ledger proxy-ledger.jsonl
```

In another terminal, send a request with `model: auto` to follow the preset order.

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

    Install the OpenAI SDK in the client environment (`python -m pip install openai`). The key below is a placeholder for the SDK. Disabling client retries makes it easier to count attempts by the proxy.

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

If the first model passes, expect HTTP `200` with headers like these:

```text
X-Cost-Router-Selected-Model: qwen2.5-coder:7b
X-Cost-Router-Selected-Tier: local-fast
X-Cost-Router-Attempts: 1
X-Cost-Router-Escalated: false
X-Cost-Router-Measured: true
```

If the second model answers, expect `qwen2.5-coder:14b`, `local-strong` and two attempts. **`Measured: true` means the proxy is using real servers, including local ones.** It does not mean a paid API was called. These local rates are zero; they don't include hardware costs.

## What triggers another attempt?

With `auto`, the proxy tries the next configured model after a connection error, timeout, non-2xx HTTP status, malformed response, or blank answer without a tool call. If `response_format` is `json_object` or `json_schema`, invalid JSON also triggers another attempt. The proxy checks syntax, not schema compliance or correctness: `{"answer":5}` could pass.

| Response | What to do |
| --- | --- |
| `400 unsupported_stream` | Omit `stream` or set it to `false`. The proxy checks the complete reply. |
| `415 unsupported_media_type` | Send `Content-Type: application/json`. |
| `429 budget_gate_blocked` | Inspect `/v1/budget`. The proxy did not send the blocked attempt. Earlier attempts may have incurred costs. |
| `503 all_tiers_failed` | Check the model names, server addresses and failure reasons. No model returned an acceptable reply. |

**Next:** stop the proxy with `Ctrl+C`, then verify the optional [request ledger](ledger.md).

```bash
cost-router ledger proxy-verify --ledger proxy-ledger.jsonl
```

`status: PASS` means the record hashes and links (`previous_hash` to `record_hash`) match, and the costs can be recomputed from stored token counts and rates. It does not verify an invoice.

## Optional settings

??? warning "Allow cloud calls only if you can send prompts and incur charges"
    `cost-router proxy --list-presets` shows configured models. The default `ollama-to-frontier` and the Apple Silicon `mlx-to-frontier` presets **can send the prompt to the cloud** if the proxy process has `OPENAI_API_KEY`. Without that key, both cloud tiers are skipped.

    | Preset | First model | Next models, in order |
    | --- | --- | --- |
    | `local-offline-only` | Ollama 7B | Ollama 14B only |
    | `ollama-to-frontier` | `qwen2.5-coder:7b` | `gpt-4.1-mini`, then `gpt-5.4` |
    | `mlx-to-frontier` | `mlx-community/Qwen2.5-Coder-7B-Instruct-4bit` | `gpt-4.1-mini`, then `gpt-5.4` |

    Start **one** of these instead of the local-only server:

    ```bash
    cost-router proxy --preset ollama-to-frontier --budget-usd 5 --max-request-usd 0.50
    ```

    ```bash
    cost-router proxy --preset mlx-to-frontier --budget-usd 5 --max-request-usd 0.50
    ```

    Before each priced attempt the proxy checks an estimate against both the process budget and the per-request limit. It returns `429` (`budget_exceeded`) instead of sending an attempt that does not fit. These are local controls, not a provider billing limit.

??? example "Inspect the server, model list and spending"
    ```bash
    curl -s http://127.0.0.1:8787/healthz
    curl -s http://127.0.0.1:8787/v1/models
    curl -s http://127.0.0.1:8787/v1/budget
    ```

    The first returns the version, preset and budget. The second lists aliases, tiers and model names, not a connectivity check. The third shows spent, reserved and remaining amounts and counters.

    `X-Cost-Router-Attempts` excludes skipped tiers. `X-Cost-Router-Estimated-Cost-Usd` uses reported usage across attempts, including rejected replies. `X-Cost-Router-Remaining-Budget-Usd` shows remaining headroom or `unlimited`. `X-Cost-Router-Ledger-Hash` is present when a record was saved with `--ledger`.

??? info "Override addresses, models or client authentication"
    Each prefix takes `_BASE_URL` or `_MODEL`. For example, `COST_ROUTER_OLLAMA_MODEL` changes the first model in `ollama-to-frontier`, **not** in `local-offline-only`.

    | Prefix | Default address |
    | --- | --- |
    | `COST_ROUTER_LOCAL_FAST`, `COST_ROUTER_LOCAL_STRONG` | `http://127.0.0.1:11434/v1` |
    | `COST_ROUTER_OLLAMA` | `http://127.0.0.1:11434/v1` |
    | `COST_ROUTER_MLX` | `http://127.0.0.1:8080/v1` |
    | `COST_ROUTER_TIER2`, `COST_ROUTER_FRONTIER` | `https://api.openai.com/v1` |

    Keep credentials in environment variables, not preset YAML. The proxy listens on `127.0.0.1` by default and checks `Host` and `Origin` in loopback mode. It refuses upstream redirects.

    Binding outside localhost requires both `--allow-remote-host` and `--auth-token-env COST_ROUTER_PROXY_TOKEN` with a nonempty token in that variable. When client authentication is enabled, send the proxy token as `Authorization: Bearer <token>` on `/v1/` requests or use it as the SDK's `api_key`. Do not use the cloud key for this.
