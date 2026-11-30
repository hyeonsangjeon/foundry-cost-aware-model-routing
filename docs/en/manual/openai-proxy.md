# OpenAI-compatible local proxy

Swap one `base_url` in your OpenAI SDK client to route requests through a local
proxy that tries a fast local model first (Ollama or Apple Silicon MLX), checks the
response, escalates to a cloud frontier model only on failure, enforces a pre-call
spending limit, and seals every request into a hash-chained cost ledger.

!!! info "Honesty labels — `measured=true` vs. `measured=false`"
    - **Offline smoke runs** (`cost-router proxy --smoke` or
      `python scripts/smoke_proxy.py`) talk to local in-process stub upstreams and
      label every response and ledger entry `measured=false`.
    - **Real upstream runs** targeting Ollama, Apple Silicon MLX, or cloud frontier
      APIs label responses and ledger entries `measured=true`.
    - Every request keeps its explicit provenance; smoke runs never masquerade as
      measured spend.

## 1. Drop-in endpoints

The proxy speaks the OpenAI Chat Completions wire format on `127.0.0.1` by default,
so existing Python, TypeScript, and `curl` callers switch with a single `base_url`
change.

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/v1/chat/completions` | Route a JSON chat completion (`Content-Type: application/json` required) across configured tiers, verify output, escalate on failure, enforce the spending limit, and append to the ledger. |
| `GET` | `/v1/models` | Return the `auto` routing alias and configured tier models in OpenAI model-list format. |
| `GET` | `/v1/budget` | Return cumulative spend, active spending limit, remaining USD budget, and request counters. |
| `GET` | `/healthz` | Liveness probe returning status, version, active preset name, and current budget snapshot (`status`, `version`, `preset`, `budget`). |

### Python OpenAI SDK quickstart

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:8787/v1",
    api_key="local-no-key-needed",
)

response = client.chat.completions.create(
    model="auto",
    messages=[
        {"role": "system", "content": "Answer concisely."},
        {"role": "user", "content": "Explain how HTTP 429 backpressure works."},
    ],
)
print(response.choices[0].message.content)
```

Passing `api_key="local-no-key-needed"` satisfies the OpenAI SDK's client-side check
without placing a real API key in application code. The proxy reads any cloud
upstream key strictly from its own environment (`OPENAI_API_KEY`).

### Inspecting models, budget, and health with `curl`

```bash
curl -s http://127.0.0.1:8787/healthz
curl -s http://127.0.0.1:8787/v1/models
curl -s http://127.0.0.1:8787/v1/budget
```

## 2. Bundled presets and environment variables

Three presets ship out of the box so you can start without writing a YAML file.
Cloud tiers are marked optional and are skipped automatically when `OPENAI_API_KEY`
is unset:

| Preset | Tier 1 (tried first) | Escalation tiers | Typical use |
| --- | --- | --- | --- |
| `ollama-to-frontier` | `local-ollama` — local Ollama (`qwen2.5-coder:7b`, `$0.00` token fee) | Optional `cloud-low-cost` (`gpt-4.1-mini`) → `cloud-frontier` (`gpt-5.4`) | Local-first coding and summarization on workstation/server GPUs with cloud escalation for hard prompts. |
| `mlx-to-frontier` | `local-mlx` — local Apple Silicon MLX (`mlx-community/Qwen2.5-Coder-7B-Instruct-4bit`, `$0.00` token fee) | Optional `cloud-low-cost` (`gpt-4.1-mini`) → `cloud-frontier` (`gpt-5.4`) | Fast on-device inference on Apple Silicon Macs with cloud escalation only when verification fails. |
| `local-offline-only` | `local-fast` — local Ollama (`qwen2.5-coder:7b`) | `local-strong` — local Ollama (`qwen2.5-coder:14b`), zero cloud calls | Air-gapped or zero-egress development where prompts must stay on localhost. |

### Launch commands

```bash
# Ollama local-first -> cloud frontier escalation, $5.00 budget cap, ledger enabled
cost-router proxy \
  --preset ollama-to-frontier \
  --port 8787 \
  --budget-usd 5.00 \
  --ledger proxy-ledger.jsonl

# Apple Silicon MLX local-first -> cloud frontier escalation
cost-router proxy \
  --preset mlx-to-frontier \
  --port 8787 \
  --budget-usd 5.00

# Strictly local routing (fast 7B -> strong 14B) with zero external calls
cost-router proxy \
  --preset local-offline-only \
  --port 8787
```

### Environment variables

Override preset defaults through standard environment variables. Secrets are read
only from the process environment, and preset YAML loading rejects forbidden inline
secret keys (`api_key`, `token`, `secret`, `password`, and similar fields) at load
time.

| Variable | Role | Default / example value |
| --- | --- | --- |
| `COST_ROUTER_OLLAMA_BASE_URL` | Base URL for the local Ollama OpenAI-compatible endpoint | `http://127.0.0.1:11434/v1` |
| `COST_ROUTER_OLLAMA_MODEL` | Local Ollama model name tried on Tier 1 | `qwen2.5-coder:7b` |
| `COST_ROUTER_MLX_BASE_URL` | Base URL for the local Apple Silicon MLX server | `http://127.0.0.1:8080/v1` |
| `COST_ROUTER_MLX_MODEL` | Local Apple Silicon MLX model identifier tried on Tier 1 | `mlx-community/Qwen2.5-Coder-7B-Instruct-4bit` |
| `OPENAI_API_KEY` | Bearer credential used by the proxy for cloud escalation tiers | *(exported in shell environment)* |
| `COST_ROUTER_FRONTIER_BASE_URL` | Base URL for the frontier OpenAI-compatible upstream | `https://api.openai.com/v1` |
| `COST_ROUTER_FRONTIER_MODEL` | Cloud frontier model identifier used on escalation | `gpt-5.4` |
| `COST_ROUTER_PROXY_TOKEN` | Example bearer token variable passed via `--auth-token-env COST_ROUTER_PROXY_TOKEN` (required together with `--allow-remote-host` for non-loopback binding) | *(exported in shell environment)* |

Optional mid-tier and offline-tier overrides are also supported (`COST_ROUTER_TIER2_BASE_URL`,
`COST_ROUTER_TIER2_MODEL`, `COST_ROUTER_LOCAL_FAST_BASE_URL`,
`COST_ROUTER_LOCAL_FAST_MODEL`, `COST_ROUTER_LOCAL_STRONG_BASE_URL`, and
`COST_ROUTER_LOCAL_STRONG_MODEL`).

## 3. Pre-call spending limit (budget gate)

When `--budget-usd` is set, the proxy evaluates the spending limit **before** calling
a priced upstream. If cumulative spend plus the projected call would exceed the
configured ceiling, the proxy short-circuits locally and returns `HTTP 429` with
error type `budget_exceeded` and code `budget_gate_blocked`:

```json
{
  "error": {
    "message": "proxy budget exceeded (max_budget_usd_exceeded): requested $0.008160, remaining $0.000100, cap $0.000100",
    "type": "budget_exceeded",
    "code": "budget_gate_blocked",
    "param": null
  }
}
```

Because the check runs before the upstream HTTP request leaves localhost, a rejected
request adds `$0.00` to your provider bill. Poll `GET /v1/budget` at any time to see
current cumulative spend and remaining headroom.

## 4. Verification and escalation

Receiving an HTTP 200 from a local model does not mean the answer is usable. Before
returning a Tier 1 completion to the caller, the proxy runs three deterministic checks
and escalates to the next tier only when one fails:

1. **HTTP or transport errors** — connection failures (for example, local runtime
   offline), timeouts, or non-2xx status codes from the local upstream.
2. **Empty output** — missing choices or blank assistant message content.
3. **Invalid JSON under `json_object`** — when the caller sets
   `response_format: {"type": "json_object"}`, the proxy parses the assistant message
   as JSON and escalates if parsing fails instead of forwarding malformed output.

```python
response = client.chat.completions.create(
    model="auto",
    response_format={"type": "json_object"},
    messages=[{"role": "user", "content": "Return {\"status\": \"ok\"} as JSON."}],
)
```

Every rejected attempt is counted in `X-Cost-Router-Attempts` and stored in the
ledger, so escalation overhead remains transparent rather than hidden behind the
winning call.

## 5. Observability response headers

Every response from `POST /v1/chat/completions` includes routing, cost, budget, and
integrity headers so callers and API gateways can log routing behavior without
parsing custom JSON fields:

| Header | Meaning |
| --- | --- |
| `X-Cost-Router-Selected-Model` | Upstream model identifier that produced the accepted answer. |
| `X-Cost-Router-Selected-Tier` | Tier label of the accepted model from the active preset (for example `local-ollama`, `local-mlx`, `local-fast`, `local-strong`, `cloud-low-cost`, or `cloud-frontier`). |
| `X-Cost-Router-Attempts` | Total upstream attempts executed for the request (`1` on first-tier pass, `2+` after escalation). |
| `X-Cost-Router-Escalated` | `true` when the request escalated past the first tier; `false` otherwise. |
| `X-Cost-Router-Estimated-Cost-Usd` | Computed USD cost for the request from recorded token usage and the active rate card. |
| `X-Cost-Router-Remaining-Budget-Usd` | Remaining USD headroom under `--budget-usd` after recording this request (or `unlimited` when uncapped). |
| `X-Cost-Router-Ledger-Hash` | SHA-256 hash of the sealed ledger record appended for this request. |
| `X-Cost-Router-Measured` | `true` for real upstream calls; `false` for local stub smoke tests. |

## 6. Hash-chained proxy ledger and cost-replay verification

Passing `--ledger proxy-ledger.jsonl` records every proxied request in an
append-only, hash-chained JSONL ledger. Each line captures the selected model, tier,
attempt count, escalation state, token usage, rate snapshot, `measured` flag,
`previous_hash`, and `record_hash`.

Verify chain integrity and recompute every recorded cost from stored usage with:

```bash
cost-router ledger proxy-verify --ledger proxy-ledger.jsonl
```

Verification checks three invariants:

- **Chain continuity** — every line's `previous_hash` matches the preceding line's
  `record_hash`.
- **Tamper detection** — modifying even a single byte in any record fails the hash
  check immediately.
- **Deterministic cost replay** — every record's USD amount is recalculated from its
  stored token counts and rate snapshot; any discrepancy fails verification.

For the underlying ledger architecture shared across offline and measured tracks, see
[Audit ledger](ledger.md).

## 7. Zero-key offline smoke test

Test the entire proxy loop — local pass, verification-driven escalation, `HTTP 429`
(`type: budget_exceeded`, `code: budget_gate_blocked`) enforcement, `X-Cost-Router-*`
headers, and ledger verification — without any API key, cloud call, or local model
download:

```bash
cost-router proxy --smoke
```

You can also run the standalone smoke script directly:

```bash
python scripts/smoke_proxy.py
```

The smoke run spins up local stub upstreams on loopback ports, exercises every code
path, verifies the emitted ledger with `proxy-verify`, and shuts everything down
cleanly. Every smoke record is marked `measured=false` (`X-Cost-Router-Measured:
false`).

## 8. Scope notes and security boundaries

- **`stream: false` in v1** — streaming responses are not yet enabled in v1 because
  the proxy buffers the full candidate completion to run empty-output and
  `json_object` verification before deciding whether to accept or escalate. Requests
  passing `stream: true` are rejected with HTTP 400 (`unsupported_stream`) instead
  of bypassing verification.
- **Loopback binding by default and gated remote binding** — the server binds to
  `127.0.0.1` by default and refuses any non-loopback `--host` unless you pass
  **both** `--allow-remote-host` **and** a non-empty bearer token via
  `--auth-token-env` (for example, `export COST_ROUTER_PROXY_TOKEN="<random-secret>"`
  with `cost-router proxy --host 0.0.0.0 --allow-remote-host --auth-token-env COST_ROUTER_PROXY_TOKEN`).
  When `--auth-token-env` is active, clients must send `Authorization: Bearer <token>`
  (or pass that token as `api_key` in the OpenAI SDK).
- **Strict `Content-Type: application/json` enforcement** — `POST /v1/chat/completions`
  requires `Content-Type: application/json`; requests missing that media type are
  rejected before parsing.
- **Loopback DNS rebinding and CSRF protection** — when bound to loopback, the proxy
  validates incoming `Host` and `Origin` headers to block DNS rebinding attacks and
  cross-site browser requests (CSRF).
- **Upstream HTTP redirects refused** — the proxy refuses 3xx HTTP redirects from
  upstream servers rather than following them automatically, so `Authorization` and
  `api-key` credentials are never forwarded cross-origin.
- **No inline credentials in YAML** — preset, policy, and pricing YAML files never
  store API keys or tokens; cloud and proxy credentials are read strictly from
  environment variables such as `OPENAI_API_KEY` and the variable named by
  `--auth-token-env`.
- **Honest labeling** — local stub smoke tests always record `measured=false`; real
  Ollama, Apple Silicon MLX, and cloud upstream calls record `measured=true`.

## Related documents

- [CLI reference](cli.md)
- [Audit ledger](ledger.md)
- [Routing-mode measured results](routing-measured-results.md)
- [Honesty Charter](../honesty.md)
