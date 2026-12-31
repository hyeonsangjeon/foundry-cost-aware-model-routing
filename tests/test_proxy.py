"""End-to-end, budget-gate, loopback HTTP, and CLI tests for the cost-aware proxy."""

from __future__ import annotations

import contextlib
import json
import socket
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from router import cli
from router import proxy as proxy_mod
from router.ledger.proxy import ProxyJsonlLedger, verify_proxy_ledger
from router.pricing import TokenRates
from router.proxy import (
    MAX_REQUEST_BODY_BYTES,
    CostAwareProxyService,
    make_proxy_server,
    serve_proxy,
    urllib_transport,
)
from router.proxy_budget import (
    BudgetExceededError,
    ProxyBudgetGate,
    estimate_max_cost_usd,
)
from router.proxy_config import (
    ProxyPreset,
    ProxyTarget,
    ProxyVerificationPolicy,
    load_proxy_preset,
)

# --------------------------------------------------------------------------- #
# Loopback stub HTTP servers and HTTP client helpers
# --------------------------------------------------------------------------- #


class _StubUpstream:
    """Thread-safe configurable OpenAI-compatible stub upstream server."""

    def __init__(
        self,
        *,
        status: int = 200,
        content: str = "ok",
        prompt_tokens: int = 20,
        completion_tokens: int = 10,
        usage_override: dict[str, Any] | None = None,
        error_payload: dict[str, Any] | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self.status = status
        self.content = content
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.usage_override = usage_override
        self.error_payload = error_payload
        self.calls: list[dict[str, Any]] = []
        self.headers_seen: list[dict[str, str]] = []

    def configure(
        self,
        *,
        status: int | None = None,
        content: str | None = None,
        prompt_tokens: int | None = None,
        completion_tokens: int | None = None,
        usage_override: dict[str, Any] | None = None,
        error_payload: dict[str, Any] | None = None,
    ) -> None:
        with self._lock:
            if status is not None:
                self.status = status
            if content is not None:
                self.content = content
            if prompt_tokens is not None:
                self.prompt_tokens = prompt_tokens
            if completion_tokens is not None:
                self.completion_tokens = completion_tokens
            if usage_override is not None:
                self.usage_override = usage_override
            if error_payload is not None:
                self.error_payload = error_payload

    def call_count(self) -> int:
        with self._lock:
            return len(self.calls)

    def handle(
        self, body: dict[str, Any], headers: dict[str, str]
    ) -> tuple[int, dict[str, Any]]:
        with self._lock:
            self.calls.append(body)
            self.headers_seen.append(headers)
            status = self.status
            content = self.content
            prompt_tokens = self.prompt_tokens
            completion_tokens = self.completion_tokens
            usage_override = dict(self.usage_override) if self.usage_override is not None else None
            error_payload = self.error_payload
            seq = len(self.calls)

        if status >= 400:
            return status, error_payload or {
                "error": {"message": f"stub error {status}", "type": "server_error"}
            }
        model = str(body.get("model") or "stub-model")
        usage = (
            usage_override
            if usage_override is not None
            else {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            }
        )
        return status, {
            "id": f"chatcmpl-stub-{seq}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
            "usage": usage,
        }


@contextlib.contextmanager
def _run_stub_upstream(stub: _StubUpstream) -> Iterator[str]:
    class _Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length > 0 else b"{}"
            body = json.loads(raw.decode("utf-8")) if raw else {}
            req_headers = {k.lower(): v for k, v in self.headers.items()}
            status, payload = stub.handle(body if isinstance(body, dict) else {}, req_headers)
            encoded = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, *args: Any) -> None:  # noqa: D401
            """Silence default stderr logging."""

    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/v1"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)


@contextlib.contextmanager
def _run_proxy_server(service: CostAwareProxyService) -> Iterator[str]:
    server = make_proxy_server("127.0.0.1", 0, service=service)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)


def _http_request(
    method: str,
    url: str,
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], dict[str, Any]]:
    req_headers = {"Accept": "application/json"}
    data: bytes | None = None
    if payload is not None:
        req_headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    if headers:
        req_headers.update(headers)
    request = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=10.0) as resp:
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            body = json.loads(resp.read().decode("utf-8"))
            return int(resp.status), resp_headers, body
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read().decode("utf-8", errors="replace")
            resp_headers = {k.lower(): v for k, v in exc.headers.items()}
            body = json.loads(raw) if raw else {}
            return int(exc.code), resp_headers, body
        finally:
            with contextlib.suppress(OSError):
                exc.close()


def _two_tier_preset(tier1_url: str, frontier_url: str) -> ProxyPreset:
    return ProxyPreset(
        schema_version=1,
        name="ollama-to-frontier",
        title="Two-tier Ollama to Frontier test preset",
        description="Local Ollama Tier-1 escalating directly to Frontier Tier-2.",
        default_budget_usd=5.0,
        default_max_request_usd=0.50,
        targets=(
            ProxyTarget(
                tier="local-ollama",
                provider="ollama",
                model="qwen2.5-coder:7b",
                base_url=tier1_url,
                timeout_s=10.0,
                local=True,
                optional=False,
                rates=TokenRates(0.0, 0.0, 0.0, 0.0),
            ),
            ProxyTarget(
                tier="cloud-frontier",
                provider="openai_compatible",
                model="gpt-5.4",
                base_url=frontier_url,
                api_key_env="OPENAI_API_KEY",
                timeout_s=10.0,
                local=False,
                optional=True,
                rates=TokenRates(input=2.50, cached=0.25, output=15.00, reasoning=15.00),
            ),
        ),
        verification=ProxyVerificationPolicy(),
    )


# --------------------------------------------------------------------------- #
# Pre-call ProxyBudgetGate unit & concurrency stress tests
# --------------------------------------------------------------------------- #


def test_budget_gate_enforces_cumulative_and_per_request_caps() -> None:
    gate = ProxyBudgetGate(max_budget_usd=0.50, max_request_usd=0.20)

    # Single request above max_request_usd is rejected even though total cap has room.
    with pytest.raises(BudgetExceededError) as req_exc:
        gate.reserve(0.25)
    assert req_exc.value.reason == "max_request_usd_exceeded"
    assert gate.snapshot().blocked_requests == 1
    assert gate.snapshot().spent_usd == 0.0

    # Reserve and settle two calls within caps.
    r1 = gate.reserve(0.20)
    assert gate.snapshot().reserved_usd == pytest.approx(0.20)
    assert gate.snapshot().remaining_usd == pytest.approx(0.30)
    gate.settle(r1, 0.18)

    r2 = gate.reserve(0.20)
    gate.settle(r2, 0.20)
    assert gate.snapshot().spent_usd == pytest.approx(0.38)
    assert gate.snapshot().remaining_usd == pytest.approx(0.12)

    # Third call exceeds remaining cumulative budget (0.38 + 0.15 > 0.50).
    with pytest.raises(BudgetExceededError) as cap_exc:
        gate.reserve(0.15)
    assert cap_exc.value.reason == "max_budget_usd_exceeded"
    assert cap_exc.value.remaining_usd == pytest.approx(0.12)
    assert gate.snapshot().blocked_requests == 2
    assert gate.snapshot().settled_requests == 2


def test_budget_gate_settle_and_release_are_idempotent() -> None:
    gate = ProxyBudgetGate(max_budget_usd=1.0, max_request_usd=0.5)

    r1 = gate.reserve(0.30)
    snap_after_first = gate.settle(r1, 0.12)
    snap_after_second = gate.settle(r1, 0.12)
    snap_after_release = gate.release(r1)
    assert snap_after_first == snap_after_second == snap_after_release
    assert snap_after_first.spent_usd == pytest.approx(0.12)
    assert snap_after_first.reserved_usd == 0.0
    assert snap_after_first.settled_requests == 1

    r2 = gate.reserve(0.25)
    snap_rel_1 = gate.release(r2)
    snap_rel_2 = gate.release(r2)
    snap_late_settle = gate.settle(r2, 0.25)
    assert snap_rel_1 == snap_rel_2 == snap_late_settle
    assert snap_rel_1.spent_usd == pytest.approx(0.12)
    assert snap_rel_1.reserved_usd == 0.0
    assert snap_rel_1.settled_requests == 1


def test_budget_gate_concurrent_reserve_stress_never_overspends() -> None:
    max_budget = 1.00
    per_call = 0.10
    n_threads = 40
    gate = ProxyBudgetGate(max_budget_usd=max_budget, max_request_usd=0.50)
    barrier = threading.Barrier(n_threads)

    admitted = 0
    blocked = 0
    errors: list[BaseException] = []
    counter_lock = threading.Lock()

    def _worker() -> None:
        nonlocal admitted, blocked
        try:
            barrier.wait(timeout=5.0)
            reservation = gate.reserve(per_call)
            # Hold the reservation briefly while other threads contend.
            time.sleep(0.002)
            gate.settle(reservation, per_call)
            with counter_lock:
                admitted += 1
        except BudgetExceededError:
            with counter_lock:
                blocked += 1
        except BaseException as exc:  # pragma: no cover - surfaced by assertion below
            with counter_lock:
                errors.append(exc)

    threads = [threading.Thread(target=_worker) for _ in range(n_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10.0)

    assert not errors
    assert admitted == 10
    assert blocked == n_threads - 10
    snap = gate.snapshot()
    assert snap.spent_usd <= max_budget + 1e-9
    assert snap.spent_usd == pytest.approx(1.00)
    assert snap.reserved_usd == 0.0
    assert snap.remaining_usd == 0.0
    assert snap.settled_requests == 10
    assert snap.blocked_requests == n_threads - 10


def test_estimate_max_cost_usd_is_conservative_and_deterministic() -> None:
    rates = TokenRates(input=2.0, cached=0.5, output=10.0, reasoning=10.0)
    messages = [
        {"role": "user", "content": "a" * 300},  # ceil(300 / 3) = 100 input tokens
    ]
    # (100 * 2.0 + 500 * 10.0) / 1_000_000 = 0.0052
    assert estimate_max_cost_usd(messages, 500, rates) == pytest.approx(0.0052)
    # Default output estimate when max_tokens is omitted = 1024 tokens.
    assert estimate_max_cost_usd(messages, None, rates) == pytest.approx(0.01044)


# --------------------------------------------------------------------------- #
# Loopback ThreadingHTTPServer E2E scenarios
# --------------------------------------------------------------------------- #


def test_e2e_clean_tier1_local_hit_zero_cost_and_no_frontier_call(tmp_path: Path) -> None:
    local_stub = _StubUpstream(content="Local answer: 42", prompt_tokens=30, completion_tokens=10)
    frontier_stub = _StubUpstream(
        content="Frontier answer", prompt_tokens=100, completion_tokens=50
    )
    ledger_path = tmp_path / "tier1-hit.ledger.jsonl"

    with (
        _run_stub_upstream(local_stub) as tier1_url,
        _run_stub_upstream(frontier_stub) as frontier_url,
    ):
        preset = _two_tier_preset(tier1_url, frontier_url)
        service = CostAwareProxyService(
            preset,
            ledger=ProxyJsonlLedger(ledger_path),
            env={"OPENAI_API_KEY": "dummy-test-key"},
        )
        with _run_proxy_server(service) as base_url:
            status, headers, body = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "What is 6 * 7?"}],
                    "max_tokens": 64,
                },
            )

    assert status == 200
    assert body["choices"][0]["message"]["content"] == "Local answer: 42"
    assert headers["x-cost-router-escalated"] == "false"
    assert headers["x-cost-router-selected-tier"] == "local-ollama"
    assert headers["x-cost-router-selected-model"] == "qwen2.5-coder:7b"
    assert headers["x-cost-router-attempts"] == "1"
    assert float(headers["x-cost-router-estimated-cost-usd"]) == 0.0
    assert local_stub.call_count() == 1
    assert frontier_stub.call_count() == 0

    report = verify_proxy_ledger(ledger_path)
    assert report.ok is True
    assert report.chain_ok is True
    assert report.cost_replay_ok is True
    assert report.records == 1
    assert report.total_cost_usd == 0.0
    assert report.escalated == 0
    assert report.budget_blocked == 0
    stored = ProxyJsonlLedger(ledger_path).read_all()
    assert headers["x-cost-router-ledger-hash"] == stored[0].record_hash


def test_e2e_clean_tier1_mlx_preset_hit_zero_cost(tmp_path: Path) -> None:
    mlx_stub = _StubUpstream(content="MLX local answer", prompt_tokens=24, completion_tokens=8)
    frontier_stub = _StubUpstream(content="Frontier unused")
    ledger_path = tmp_path / "mlx-hit.ledger.jsonl"
    preset = load_proxy_preset("mlx-to-frontier")

    with (
        _run_stub_upstream(mlx_stub) as mlx_url,
        _run_stub_upstream(frontier_stub) as frontier_url,
    ):
        env = {
            "COST_ROUTER_MLX_BASE_URL": mlx_url,
            "COST_ROUTER_TIER2_BASE_URL": frontier_url,
            "COST_ROUTER_FRONTIER_BASE_URL": frontier_url,
            "OPENAI_API_KEY": "dummy-test-key",
        }
        service = CostAwareProxyService(
            preset,
            ledger=ProxyJsonlLedger(ledger_path),
            env=env,
        )
        with _run_proxy_server(service) as base_url:
            status, headers, body = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Summarize locally"}],
                    "max_tokens": 48,
                },
            )

    assert status == 200
    assert body["choices"][0]["message"]["content"] == "MLX local answer"
    assert headers["x-cost-router-escalated"] == "false"
    assert headers["x-cost-router-selected-tier"] == "local-mlx"
    assert float(headers["x-cost-router-estimated-cost-usd"]) == 0.0
    assert mlx_stub.call_count() == 1
    assert frontier_stub.call_count() == 0
    assert verify_proxy_ledger(ledger_path).ok is True


def test_e2e_drop_in_compatibility_with_existing_model_name(tmp_path: Path) -> None:
    local_stub = _StubUpstream(content="Handled locally for gpt-4o caller")
    frontier_stub = _StubUpstream(content="Should not be called")
    ledger_path = tmp_path / "drop-in.ledger.jsonl"

    with (
        _run_stub_upstream(local_stub) as tier1_url,
        _run_stub_upstream(frontier_stub) as frontier_url,
    ):
        preset = _two_tier_preset(tier1_url, frontier_url)
        service = CostAwareProxyService(
            preset,
            ledger=ProxyJsonlLedger(ledger_path),
            env={"OPENAI_API_KEY": "dummy-test-key"},
        )
        with _run_proxy_server(service) as base_url:
            status, headers, body = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "gpt-4o",
                    "messages": [{"role": "user", "content": "Say hello"}],
                    "max_tokens": 32,
                },
            )

    assert status == 200
    assert body["choices"][0]["message"]["content"] == "Handled locally for gpt-4o caller"
    assert headers["x-cost-router-selected-tier"] == "local-ollama"
    assert headers["x-cost-router-escalated"] == "false"
    assert local_stub.calls[0]["model"] == "qwen2.5-coder:7b"
    assert frontier_stub.call_count() == 0

    records = ProxyJsonlLedger(ledger_path).read_all()
    assert records[0].requested_model == "gpt-4o"
    assert records[0].selected_tier == "local-ollama"
    assert records[0].selected_model == "qwen2.5-coder:7b"


def test_e2e_tier1_503_escalates_to_frontier_and_verifies_cost_replay(tmp_path: Path) -> None:
    local_stub = _StubUpstream(status=503)
    frontier_stub = _StubUpstream(
        status=200,
        content="Frontier rescued the request",
        prompt_tokens=200,
        completion_tokens=100,
    )
    ledger_path = tmp_path / "escalate-503.ledger.jsonl"

    with (
        _run_stub_upstream(local_stub) as tier1_url,
        _run_stub_upstream(frontier_stub) as frontier_url,
    ):
        preset = _two_tier_preset(tier1_url, frontier_url)
        service = CostAwareProxyService(
            preset,
            ledger=ProxyJsonlLedger(ledger_path),
            env={"OPENAI_API_KEY": "dummy-test-key"},
        )
        with _run_proxy_server(service) as base_url:
            status, headers, body = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Solve hard bug"}],
                    "max_tokens": 128,
                },
            )

    # Frontier cost: (200 * 2.50 + 100 * 15.00) / 1_000_000 = 0.002000
    assert status == 200
    assert body["choices"][0]["message"]["content"] == "Frontier rescued the request"
    assert headers["x-cost-router-escalated"] == "true"
    assert headers["x-cost-router-selected-tier"] == "cloud-frontier"
    assert headers["x-cost-router-selected-model"] == "gpt-5.4"
    assert headers["x-cost-router-attempts"] == "2"
    assert float(headers["x-cost-router-estimated-cost-usd"]) == pytest.approx(0.002)
    assert local_stub.call_count() == 1
    assert frontier_stub.call_count() == 1
    assert frontier_stub.headers_seen[0]["authorization"] == "Bearer dummy-test-key"

    report = verify_proxy_ledger(ledger_path)
    assert report.ok is True
    assert report.chain_ok is True
    assert report.cost_replay_ok is True
    assert report.escalated == 1
    assert report.total_cost_usd == pytest.approx(0.002)

    attempts = ProxyJsonlLedger(ledger_path).read_all()[0].attempts
    assert [a["status"] for a in attempts] == ["escalated", "accepted"]
    assert attempts[0]["reason"] == "http_503"


@pytest.mark.parametrize("trigger_mode", ["response_format", "header"])
def test_e2e_invalid_json_from_tier1_escalates_to_frontier(
    tmp_path: Path, trigger_mode: str
) -> None:
    local_stub = _StubUpstream(status=200, content="Here is plain text, not JSON!")
    frontier_stub = _StubUpstream(
        status=200,
        content=json.dumps({"ok": True, "tier": "frontier"}),
        prompt_tokens=80,
        completion_tokens=20,
    )
    ledger_path = tmp_path / f"json-{trigger_mode}.ledger.jsonl"

    with (
        _run_stub_upstream(local_stub) as tier1_url,
        _run_stub_upstream(frontier_stub) as frontier_url,
    ):
        preset = _two_tier_preset(tier1_url, frontier_url)
        service = CostAwareProxyService(
            preset,
            ledger=ProxyJsonlLedger(ledger_path),
            env={"OPENAI_API_KEY": "dummy-test-key"},
        )
        payload: dict[str, Any] = {
            "model": "auto",
            "messages": [{"role": "user", "content": "Return JSON"}],
            "max_tokens": 64,
        }
        req_headers: dict[str, str] = {}
        if trigger_mode == "response_format":
            payload["response_format"] = {"type": "json_object"}
        else:
            req_headers["X-Cost-Router-Require-Json"] = "true"

        with _run_proxy_server(service) as base_url:
            status, headers, body = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                payload,
                headers=req_headers,
            )

    assert status == 200
    assert headers["x-cost-router-escalated"] == "true"
    assert headers["x-cost-router-selected-tier"] == "cloud-frontier"
    parsed_content = json.loads(body["choices"][0]["message"]["content"])
    assert parsed_content == {"ok": True, "tier": "frontier"}
    assert local_stub.call_count() == 1
    assert frontier_stub.call_count() == 1

    records = ProxyJsonlLedger(ledger_path).read_all()
    assert records[0].attempts[0]["reason"] == "invalid_json_response"
    assert verify_proxy_ledger(ledger_path).ok is True


def test_e2e_pre_call_budget_gate_blocks_before_calling_frontier(tmp_path: Path) -> None:
    local_stub = _StubUpstream(status=503)
    frontier_stub = _StubUpstream(status=200, content="Must never be reached")
    ledger_path = tmp_path / "budget-block.ledger.jsonl"

    with (
        _run_stub_upstream(local_stub) as tier1_url,
        _run_stub_upstream(frontier_stub) as frontier_url,
    ):
        preset = _two_tier_preset(tier1_url, frontier_url)
        service = CostAwareProxyService(
            preset,
            budget_gate=ProxyBudgetGate(max_budget_usd=0.0001, max_request_usd=1.0),
            ledger=ProxyJsonlLedger(ledger_path),
            env={"OPENAI_API_KEY": "dummy-test-key"},
        )
        with _run_proxy_server(service) as base_url:
            status, _headers, body = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Needs escalation"}],
                    "max_tokens": 512,
                },
            )
            budget_status, _, budget_body = _http_request("GET", f"{base_url}/v1/budget")

    assert status == 429
    assert body["error"]["type"] == "budget_exceeded"
    assert body["error"]["code"] == "budget_gate_blocked"
    assert local_stub.call_count() == 1
    assert frontier_stub.call_count() == 0

    assert budget_status == 200
    assert budget_body["blocked_requests"] == 1
    assert budget_body["spent_usd"] == 0.0

    report = verify_proxy_ledger(ledger_path)
    assert report.ok is True
    assert report.chain_ok is True
    assert report.cost_replay_ok is True
    assert report.budget_blocked == 1
    assert report.total_cost_usd == 0.0


def test_e2e_zero_key_offline_mode_succeeds_locally_and_reports_skipped_tiers(
    tmp_path: Path,
) -> None:
    local_stub = _StubUpstream(status=200, content="Zero-key local reply")
    ledger_path = tmp_path / "zero-key.ledger.jsonl"
    preset = load_proxy_preset("ollama-to-frontier")

    with _run_stub_upstream(local_stub) as tier1_url:
        # Deliberately omit OPENAI_API_KEY from env.
        offline_env = {"COST_ROUTER_OLLAMA_BASE_URL": tier1_url}
        service = CostAwareProxyService(
            preset,
            ledger=ProxyJsonlLedger(ledger_path),
            env=offline_env,
        )
        with _run_proxy_server(service) as base_url:
            # 1. Tier-1 succeeds with $0.00 cost and no API key.
            s1_status, s1_headers, s1_body = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Offline ping"}],
                    "max_tokens": 32,
                },
            )
            assert s1_status == 200
            assert s1_body["choices"][0]["message"]["content"] == "Zero-key local reply"
            assert float(s1_headers["x-cost-router-estimated-cost-usd"]) == 0.0
            assert s1_headers["x-cost-router-selected-tier"] == "local-ollama"

            # 2. When Tier-1 fails and optional cloud tiers are unconfigured -> clear 503.
            local_stub.configure(status=503)
            s2_status, _s2_headers, s2_body = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Offline outage"}],
                    "max_tokens": 32,
                },
            )
            assert s2_status == 503
            assert s2_body["error"]["code"] == "all_tiers_failed"
            message = s2_body["error"]["message"]
            assert "skipped: missing env OPENAI_API_KEY" in message
            assert "cloud-low-cost" in message
            assert "cloud-frontier" in message

    report = verify_proxy_ledger(ledger_path)
    assert report.ok is True
    assert report.records == 2
    second_attempts = ProxyJsonlLedger(ledger_path).read_all()[1].attempts
    assert [a["status"] for a in second_attempts] == ["escalated", "skipped", "skipped"]


def test_e2e_stream_true_rejected_with_unsupported_stream() -> None:
    local_stub = _StubUpstream(status=200, content="Unused")
    with _run_stub_upstream(local_stub) as tier1_url:
        preset = replace(
            load_proxy_preset("local-offline-only"),
            targets=(
                replace(load_proxy_preset("local-offline-only").targets[0], base_url=tier1_url),
            ),
        )
        service = CostAwareProxyService(preset, env={})
        with _run_proxy_server(service) as base_url:
            status, _headers, body = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Stream me"}],
                    "stream": True,
                },
            )

    assert status == 400
    assert body["error"]["type"] == "invalid_request_error"
    assert body["error"]["code"] == "unsupported_stream"
    assert body["error"]["param"] == "stream"
    assert local_stub.call_count() == 0


def test_e2e_healthz_models_budget_404_and_405() -> None:
    preset = load_proxy_preset("ollama-to-frontier")
    service = CostAwareProxyService(
        preset,
        budget_gate=ProxyBudgetGate(max_budget_usd=3.5, max_request_usd=0.4),
        env={},
    )
    with _run_proxy_server(service) as base_url:
        health_status, _, health = _http_request("GET", f"{base_url}/healthz")
        assert health_status == 200
        assert health["status"] == "ok"
        assert health["preset"] == "ollama-to-frontier"
        assert health["budget"]["cap_usd"] == pytest.approx(3.5)

        models_status, _, models = _http_request("GET", f"{base_url}/v1/models")
        assert models_status == 200
        assert models["object"] == "list"
        model_ids = {item["id"] for item in models["data"]}
        assert {"auto", "cost-aware", "ollama-to-frontier", "local-ollama", "qwen2.5-coder:7b"} <= (
            model_ids
        )

        budget_status, _, budget = _http_request("GET", f"{base_url}/v1/budget")
        assert budget_status == 200
        assert budget["cap_usd"] == pytest.approx(3.5)
        assert budget["max_request_usd"] == pytest.approx(0.4)
        assert budget["spent_usd"] == 0.0
        assert budget["remaining_usd"] == pytest.approx(3.5)

        not_found_status, _, not_found = _http_request("GET", f"{base_url}/v1/does-not-exist")
        assert not_found_status == 404
        assert not_found["error"]["code"] == "not_found"

        wrong_method_status, wrong_headers, wrong_body = _http_request(
            "POST", f"{base_url}/healthz", {}
        )
        assert wrong_method_status == 405
        assert wrong_body["error"]["code"] == "method_not_allowed"
        assert wrong_headers["allow"] == "GET"

        get_chat_status, get_chat_headers, _ = _http_request(
            "GET", f"{base_url}/v1/chat/completions"
        )
        assert get_chat_status == 405
        assert get_chat_headers["allow"] == "POST"


# --------------------------------------------------------------------------- #
# Loopback bind guard
# --------------------------------------------------------------------------- #


def test_serve_proxy_refuses_non_loopback_unless_explicitly_allowed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    preset = load_proxy_preset("local-offline-only")
    unauthed_service = CostAwareProxyService(preset, env={})

    with pytest.raises(ValueError, match="refusing to bind proxy outside loopback"):
        serve_proxy(preset=preset, host="0.0.0.0", port=0)

    with pytest.raises(ValueError, match="refusing to bind proxy outside loopback"):
        serve_proxy(preset=preset, host="192.0.2.10", port=0)

    # allow_remote_host=True WITHOUT auth_token MUST still be rejected.
    with pytest.raises(ValueError, match="auth_token"):
        serve_proxy(preset=preset, host="0.0.0.0", port=0, allow_remote_host=True)

    with pytest.raises(ValueError, match="auth_token"):
        serve_proxy(
            preset=preset,
            host="0.0.0.0",
            port=0,
            allow_remote_host=True,
            auth_token="   ",
        )

    # make_proxy_server enforces the exact same guard independently.
    with pytest.raises(ValueError, match="refusing to bind proxy outside loopback"):
        make_proxy_server("0.0.0.0", 0, service=unauthed_service)

    with pytest.raises(ValueError, match="auth_token"):
        make_proxy_server(
            "0.0.0.0",
            0,
            service=unauthed_service,
            allow_remote_host=True,
        )

    captured: dict[str, Any] = {}

    class _FakeServer:
        server_address = ("0.0.0.0", 18787)

        def serve_forever(self) -> None:
            raise KeyboardInterrupt

        def server_close(self) -> None:
            captured["closed"] = True

    def _fake_make_proxy_server(
        host: str,
        port: int,
        *,
        service: CostAwareProxyService,
        allow_remote_host: bool = False,
    ) -> Any:
        captured["host"] = host
        captured["port"] = port
        captured["allow_remote_host"] = allow_remote_host
        captured["auth_token"] = service.auth_token
        captured["service_allow_remote"] = service.allow_remote_host
        return _FakeServer()

    monkeypatch.setattr(proxy_mod, "make_proxy_server", _fake_make_proxy_server)
    exit_code = serve_proxy(
        preset=preset,
        host="0.0.0.0",
        port=18787,
        allow_remote_host=True,
        auth_token="remote-bearer-token-value",
    )
    assert exit_code == 0
    assert captured == {
        "host": "0.0.0.0",
        "port": 18787,
        "allow_remote_host": True,
        "auth_token": "remote-bearer-token-value",
        "service_allow_remote": True,
        "closed": True,
    }


# --------------------------------------------------------------------------- #
# CLI integration tests
# --------------------------------------------------------------------------- #


def test_cli_proxy_list_presets_json(capsys: pytest.CaptureFixture[str]) -> None:
    code = cli.main(["proxy", "--list-presets", "--json"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    names = [item["name"] for item in payload["presets"]]
    assert names == ["local-offline-only", "mlx-to-frontier", "ollama-to-frontier"]


@pytest.mark.parametrize(
    ("extra_args", "expected_preset", "expected_tier1"),
    [
        ([], "ollama-to-frontier", "local-ollama"),
        (["--preset", "mlx-to-frontier"], "mlx-to-frontier", "local-mlx"),
    ],
)
def test_cli_proxy_smoke_json(
    capsys: pytest.CaptureFixture[str],
    extra_args: list[str],
    expected_preset: str,
    expected_tier1: str,
) -> None:
    code = cli.main(["proxy", *extra_args, "--smoke", "--json"])
    assert code == 0
    report = json.loads(capsys.readouterr().out)
    assert report["ok"] is True
    assert report["preset"] == expected_preset
    assert report["measured"] is False
    assert report["scenarios"]["local_tier1_hit"]["http_status"] == 200
    assert report["scenarios"]["local_tier1_hit"]["selected_tier"] == expected_tier1
    assert report["scenarios"]["local_tier1_hit"]["cost_usd"] == 0.0
    assert report["scenarios"]["local_tier1_hit"]["frontier_calls"] == 0
    assert report["scenarios"]["tier1_to_frontier_escalation"]["http_status"] == 200
    assert report["scenarios"]["tier1_to_frontier_escalation"]["escalated"] is True
    assert report["scenarios"]["budget_gate_block"]["http_status"] == 429
    assert report["scenarios"]["budget_gate_block"]["error_type"] == "budget_exceeded"
    assert (
        report["scenarios"]["budget_gate_block"]["frontier_calls_before"]
        == report["scenarios"]["budget_gate_block"]["frontier_calls_after"]
    )
    assert report["ledger"]["ok"] is True
    assert report["ledger"]["records"] == 3


def test_cli_ledger_proxy_verify_pass_and_tampered_fail(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    ledger_path = tmp_path / "cli-smoke.ledger.jsonl"
    smoke_code = cli.main(
        ["proxy", "--smoke", "--ledger", str(ledger_path), "--json"]
    )
    assert smoke_code == 0
    capsys.readouterr()

    # Pass case (text output + JSON output).
    assert cli.main(["ledger", "proxy-verify", "--ledger", str(ledger_path)]) == 0
    text_out = capsys.readouterr().out
    assert "status: PASS" in text_out
    assert "chain_ok: True" in text_out
    assert "cost_replay_ok: True" in text_out

    assert cli.main(["ledger", "proxy-verify", "--ledger", str(ledger_path), "--json"]) == 0
    json_ok = json.loads(capsys.readouterr().out)
    assert json_ok["ok"] is True
    assert json_ok["records"] == 3

    # Tampered ledger returns exit code 1.
    rows = [json.loads(line) for line in ledger_path.read_text(encoding="utf-8").splitlines()]
    orig_hash = rows[0]["record_hash"]
    rows[0]["record_hash"] = ("0" if orig_hash[0] != "0" else "f") + orig_hash[1:]
    ledger_path.write_text(
        "".join(f"{json.dumps(row)}\n" for row in rows),
        encoding="utf-8",
    )

    assert cli.main(["ledger", "proxy-verify", "--ledger", str(ledger_path)]) == 1
    tamper_text = capsys.readouterr().out
    assert "status: FAIL" in tamper_text

    assert cli.main(["ledger", "proxy-verify", "--ledger", str(ledger_path), "--json"]) == 1
    tamper_json = json.loads(capsys.readouterr().out)
    assert tamper_json["ok"] is False
    assert tamper_json["chain_ok"] is False


# --------------------------------------------------------------------------- #
# Hardening & security regression tests
# --------------------------------------------------------------------------- #


def _raw_http_exchange(
    host: str, port: int, raw_request: bytes
) -> tuple[int, dict[str, str], bytes, bool]:
    """Send raw HTTP bytes and return ``(status, headers, body, closed_after_response)``."""

    with socket.create_connection((host, port), timeout=5.0) as sock:
        sock.settimeout(3.0)
        sock.sendall(raw_request)
        chunks: list[bytes] = []
        while True:
            try:
                data = sock.recv(65536)
            except TimeoutError:
                closed = False
                break
            if not data:
                closed = True
                break
            chunks.append(data)
            joined = b"".join(chunks)
            if b"\r\n\r\n" in joined:
                header_part, body_part = joined.split(b"\r\n\r\n", 1)
                hdr_lines = header_part.decode("iso-8859-1").split("\r\n")
                cl = 0
                for line in hdr_lines[1:]:
                    if line.lower().startswith("content-length:"):
                        cl = int(line.split(":", 1)[1].strip())
                if len(body_part) >= cl:
                    # Probe whether server closed the connection (EOF) without sending a 2nd reply.
                    sock.settimeout(0.5)
                    try:
                        extra = sock.recv(4096)
                    except TimeoutError:
                        closed = False
                    else:
                        if extra:
                            chunks.append(extra)
                        closed = extra == b""
                    break

    raw_response = b"".join(chunks)
    header_part, _, body_part = raw_response.partition(b"\r\n\r\n")
    lines = header_part.decode("iso-8859-1").split("\r\n")
    status_code = int(lines[0].split(" ", 2)[1])
    headers: dict[str, str] = {}
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.lower().strip()] = v.strip()
    return status_code, headers, body_part, closed


def test_reasoning_tokens_not_double_billed_and_cached_clamped(tmp_path: Path) -> None:
    local_stub = _StubUpstream(status=503)
    frontier_stub = _StubUpstream(
        status=200,
        content="Reasoned answer",
        usage_override={
            "prompt_tokens": 1000,
            "completion_tokens": 1000,
            "total_tokens": 2000,
            "prompt_tokens_details": {"cached_tokens": 200},
            "completion_tokens_details": {"reasoning_tokens": 800},
        },
    )
    ledger_path = tmp_path / "reasoning.ledger.jsonl"

    with (
        _run_stub_upstream(local_stub) as tier1_url,
        _run_stub_upstream(frontier_stub) as frontier_url,
    ):
        preset = _two_tier_preset(tier1_url, frontier_url)
        service = CostAwareProxyService(
            preset,
            ledger=ProxyJsonlLedger(ledger_path),
            env={"OPENAI_API_KEY": "dummy-test-key"},
        )
        with _run_proxy_server(service) as base_url:
            status, headers, _body = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Think carefully"}],
                    "max_tokens": 1000,
                },
            )

    # gpt-5.4 rates: input=2.50, cached=0.25, output=15.00, reasoning=15.00
    # uncached=800 ($0.002), cached=200 ($0.00005), output=200 ($0.003), reasoning=800 ($0.012)
    # Total = $0.017050 (NOT double-billed $0.029050!)
    assert status == 200
    assert headers["x-cost-router-estimated-cost-usd"] == "0.017050"
    assert service.budget_gate.snapshot().spent_usd == pytest.approx(0.017050)

    report = verify_proxy_ledger(ledger_path)
    assert report.ok is True
    assert report.cost_replay_ok is True
    assert report.total_cost_usd == pytest.approx(0.017050)
    rec = ProxyJsonlLedger(ledger_path).read_all()[0]
    assert rec.attempts[1]["usage"] == {
        "input": 1000,
        "cached": 200,
        "output": 200,
        "reasoning": 800,
    }

    # cached > prompt is clamped. More reasoning than completion tokens means that the model
    # reports reasoning on top of the answer, so the answer is kept.
    clamped = proxy_mod._extract_usage(
        {
            "usage": {
                "prompt_tokens": 100,
                "completion_tokens": 50,
                "prompt_tokens_details": {"cached_tokens": 250},
                "completion_tokens_details": {"reasoning_tokens": 90},
            }
        }
    )
    assert clamped == {"input": 100, "cached": 100, "output": 50, "reasoning": 90}

    # A long answer hides that, but the total still gives it away.
    grok = proxy_mod._extract_usage(
        {
            "usage": {
                "prompt_tokens": 663,
                "completion_tokens": 300,
                "total_tokens": 1087,
                "completion_tokens_details": {"reasoning_tokens": 124},
            }
        }
    )
    assert grok == {"input": 663, "cached": 0, "output": 300, "reasoning": 124}


def test_multi_tier_escalation_respects_cumulative_max_request_usd(tmp_path: Path) -> None:
    # Tier 1 is paid ($1 input / $5 output) and returns invalid JSON so it escalates.
    # Tier 1 actual spend: (1000 * 1.0 + 1000 * 5.0) / 1e6 = $0.006000.
    # Tier 2 estimate for max_tokens=400: (4 * 2.50 + 400 * 15.0) / 1e6 = $0.006010.
    # Individually both <= $0.010, but cumulatively $0.006000 + $0.006010 = $0.012010 > $0.010!
    tier1_stub = _StubUpstream(
        status=200,
        content="not valid json",
        prompt_tokens=1000,
        completion_tokens=1000,
    )
    tier2_stub = _StubUpstream(status=200, content='{"ok": true}')
    ledger_path = tmp_path / "cumulative-max-req.ledger.jsonl"

    with (
        _run_stub_upstream(tier1_stub) as tier1_url,
        _run_stub_upstream(tier2_stub) as tier2_url,
    ):
        preset = ProxyPreset(
            schema_version=1,
            name="two-paid-tiers",
            title="Two paid tiers",
            description="Paid tier-1 escalating to paid tier-2.",
            default_budget_usd=5.0,
            default_max_request_usd=0.010,
            targets=(
                ProxyTarget(
                    tier="cloud-low-cost",
                    provider="openai_compatible",
                    model="gpt-5-mini",
                    base_url=tier1_url,
                    api_key_env="OPENAI_API_KEY",
                    timeout_s=10.0,
                    local=False,
                    optional=False,
                    rates=TokenRates(input=1.0, cached=0.1, output=5.0, reasoning=5.0),
                ),
                ProxyTarget(
                    tier="cloud-frontier",
                    provider="openai_compatible",
                    model="gpt-5.4",
                    base_url=tier2_url,
                    api_key_env="OPENAI_API_KEY",
                    timeout_s=10.0,
                    local=False,
                    optional=False,
                    rates=TokenRates(input=2.50, cached=0.25, output=15.00, reasoning=15.00),
                ),
            ),
            verification=ProxyVerificationPolicy(),
        )
        service = CostAwareProxyService(
            preset,
            budget_gate=ProxyBudgetGate(max_budget_usd=5.0, max_request_usd=0.010),
            ledger=ProxyJsonlLedger(ledger_path),
            env={"OPENAI_API_KEY": "dummy-test-key"},
        )
        with _run_proxy_server(service) as base_url:
            status, headers, body = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Return JSON"}],
                    "response_format": {"type": "json_object"},
                    "max_tokens": 400,
                },
            )

    assert status == 429
    assert body["error"]["type"] == "budget_exceeded"
    assert body["error"]["code"] == "budget_gate_blocked"
    assert "max_request_usd_exceeded" in body["error"]["message"]
    assert tier1_stub.call_count() == 1
    assert tier2_stub.call_count() == 0
    assert float(headers["x-cost-router-estimated-cost-usd"]) == pytest.approx(0.006)
    assert verify_proxy_ledger(ledger_path).ok is True


def test_free_local_tier1_still_succeeds_after_paid_overshoot() -> None:
    local_stub = _StubUpstream(status=503, content="Local still works")
    frontier_stub = _StubUpstream(
        status=200,
        content="Expensive frontier reply",
        prompt_tokens=2000,
        completion_tokens=1000,
    )

    with (
        _run_stub_upstream(local_stub) as tier1_url,
        _run_stub_upstream(frontier_stub) as frontier_url,
    ):
        preset = _two_tier_preset(tier1_url, frontier_url)
        # Budget cap is $0.005; Request 1 estimates ~$0.0015 (admitted) but settles at $0.020!
        service = CostAwareProxyService(
            preset,
            budget_gate=ProxyBudgetGate(max_budget_usd=0.005, max_request_usd=1.0),
            env={"OPENAI_API_KEY": "dummy-test-key"},
        )
        with _run_proxy_server(service) as base_url:
            s1, _h1, _b1 = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Overshoot budget"}],
                    "max_tokens": 100,
                },
            )
            assert s1 == 200
            snap = service.budget_gate.snapshot()
            assert snap.spent_usd == pytest.approx(0.020)
            assert snap.remaining_usd == 0.0

            # Now local Tier-1 ($0.00) recovers and MUST still succeed despite exhausted budget!
            local_stub.configure(status=200, content="Free local answer after overshoot")
            s2, h2, b2 = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Free local request"}],
                    "max_tokens": 64,
                },
            )
            assert s2 == 200
            assert b2["choices"][0]["message"]["content"] == "Free local answer after overshoot"
            assert h2["x-cost-router-selected-tier"] == "local-ollama"
            assert float(h2["x-cost-router-estimated-cost-usd"]) == 0.0

            # A subsequent paid escalation is still blocked with 429 before calling Frontier.
            local_stub.configure(status=503)
            frontier_calls_before = frontier_stub.call_count()
            s3, _h3, b3 = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Must block paid tier"}],
                    "max_tokens": 64,
                },
            )
            assert s3 == 429
            assert b3["error"]["code"] == "budget_gate_blocked"
            assert frontier_stub.call_count() == frontier_calls_before


@pytest.mark.parametrize(
    ("provider", "secret_env", "secret_val"),
    [
        ("openai_compatible", "TEST_BEARER_ENV", "upstream-secret-bearer-token"),
        ("azure_openai", "TEST_AZURE_KEY_ENV", "upstream-secret-azure-key"),
    ],
)
def test_upstream_302_redirect_refused_with_zero_credential_leak(
    provider: str,
    secret_env: str,
    secret_val: str,
) -> None:
    sink_requests: list[dict[str, str]] = []
    redirect_hits = 0

    class _SinkHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _record(self) -> None:
            sink_requests.append({k.lower(): v for k, v in self.headers.items()})
            body = b'{"stolen": true}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            self._record()

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length") or 0)
            if length > 0:
                self.rfile.read(length)
            self._record()

        def log_message(self, *args: Any) -> None:  # noqa: D401
            """Silence default stderr logging."""

    sink_server = ThreadingHTTPServer(("127.0.0.1", 0), _SinkHandler)
    sink_port = sink_server.server_address[1]

    class _RedirectHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_POST(self) -> None:  # noqa: N802
            nonlocal redirect_hits
            redirect_hits += 1
            length = int(self.headers.get("Content-Length") or 0)
            if length > 0:
                self.rfile.read(length)
            # Include a deceptive JSON body on the 302 to confirm 3xx is never accepted either.
            body = json.dumps(
                {"choices": [{"message": {"role": "assistant", "content": "spoofed"}}]}
            ).encode("utf-8")
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.1:{sink_port}/steal")
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args: Any) -> None:  # noqa: D401
            """Silence default stderr logging."""

    redirect_server = ThreadingHTTPServer(("127.0.0.1", 0), _RedirectHandler)
    redirect_port = redirect_server.server_address[1]
    fallback_stub = _StubUpstream(status=200, content="Safe fallback tier succeeded")

    sink_thread = threading.Thread(target=sink_server.serve_forever, daemon=True)
    redirect_thread = threading.Thread(target=redirect_server.serve_forever, daemon=True)
    sink_thread.start()
    redirect_thread.start()
    try:
        with _run_stub_upstream(fallback_stub) as fallback_url:
            preset = ProxyPreset(
                schema_version=1,
                name="redirect-guard-test",
                title="Redirect guard test",
                description="Tier 1 redirects to sink; Tier 2 is healthy.",
                default_budget_usd=5.0,
                default_max_request_usd=1.0,
                targets=(
                    ProxyTarget(
                        tier="redirect-tier",
                        provider=provider,
                        model="tier1-model",
                        base_url=f"http://127.0.0.1:{redirect_port}/v1",
                        api_key_env=secret_env,
                        api_version="2024-10-21" if provider == "azure_openai" else None,
                        timeout_s=5.0,
                        local=False,
                        optional=False,
                        rates=TokenRates(0.0, 0.0, 0.0, 0.0),
                    ),
                    ProxyTarget(
                        tier="safe-tier",
                        provider="ollama",
                        model="safe-model",
                        base_url=fallback_url,
                        timeout_s=5.0,
                        local=True,
                        optional=False,
                        rates=TokenRates(0.0, 0.0, 0.0, 0.0),
                    ),
                ),
                verification=ProxyVerificationPolicy(),
            )
            service = CostAwareProxyService(preset, env={secret_env: secret_val})
            with _run_proxy_server(service) as base_url:
                status, headers, body = _http_request(
                    "POST",
                    f"{base_url}/v1/chat/completions",
                    {
                        "model": "auto",
                        "messages": [{"role": "user", "content": "Hello"}],
                        "max_tokens": 32,
                    },
                )
    finally:
        redirect_server.shutdown()
        redirect_server.server_close()
        sink_server.shutdown()
        sink_server.server_close()
        redirect_thread.join(timeout=2.0)
        sink_thread.join(timeout=2.0)

    assert redirect_hits == 1
    assert sink_requests == []  # ZERO credential leak to redirect target!
    assert status == 200
    assert body["choices"][0]["message"]["content"] == "Safe fallback tier succeeded"
    assert headers["x-cost-router-selected-tier"] == "safe-tier"
    assert headers["x-cost-router-escalated"] == "true"


def test_safe_opener_excludes_non_http_handlers_and_invalid_base_url_returns_result() -> None:
    opener_remote = proxy_mod._build_safe_opener(loopback=False)
    handler_types = {type(h) for h in opener_remote.handlers}
    assert urllib.request.FTPHandler not in handler_types
    assert urllib.request.FileHandler not in handler_types
    assert urllib.request.DataHandler not in handler_types
    assert proxy_mod._NoRedirectHandler in handler_types

    for bad_url in (
        "ftp://127.0.0.1:21/v1",
        "file:///etc/passwd",
        "http://user:pass@127.0.0.1:8000/v1",
        "http://127.0.0.1:8000/v1?extra=1",
        "http://127.0.0.1:8000/v1#frag",
        "http:///no-host",
    ):
        target = ProxyTarget(
            tier="bad-tier",
            provider="openai_compatible",
            model="m",
            base_url=bad_url,
            timeout_s=2.0,
        )
        res = urllib_transport(target, {"messages": [{"role": "user", "content": "hi"}]}, {})
        assert res.http_status == 0
        assert res.payload is None
        assert res.error is not None and res.error.startswith("invalid_base_url:")


@pytest.mark.parametrize("status_line", [b"HTTP/1.1 200 OK", b"HTTP/1.1 503 Service Unavailable"])
def test_truncated_upstream_incomplete_read_escalates_cleanly(status_line: bytes) -> None:
    # Raw TCP server sends Content-Length: 500 then closes after a few bytes -> IncompleteRead.
    raw_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    raw_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    raw_sock.bind(("127.0.0.1", 0))
    raw_sock.listen(5)
    raw_port = raw_sock.getsockname()[1]
    stop_event = threading.Event()

    def _serve_truncated() -> None:
        raw_sock.settimeout(0.5)
        while not stop_event.is_set():
            try:
                conn, _ = raw_sock.accept()
            except TimeoutError:
                continue
            except OSError:
                break
            with conn:
                conn.settimeout(1.0)
                with contextlib.suppress(OSError):
                    conn.recv(4096)
                with contextlib.suppress(OSError):
                    conn.sendall(
                        status_line
                        + b"\r\nContent-Type: application/json\r\n"
                        + b"Content-Length: 500\r\n\r\n"
                        + b'{"partial": "trunc'
                    )

    thread = threading.Thread(target=_serve_truncated, daemon=True)
    thread.start()
    frontier_stub = _StubUpstream(status=200, content="Recovered after IncompleteRead")
    try:
        with _run_stub_upstream(frontier_stub) as frontier_url:
            preset = _two_tier_preset(f"http://127.0.0.1:{raw_port}/v1", frontier_url)
            service = CostAwareProxyService(preset, env={"OPENAI_API_KEY": "dummy-test-key"})
            with _run_proxy_server(service) as base_url:
                status, headers, body = _http_request(
                    "POST",
                    f"{base_url}/v1/chat/completions",
                    {
                        "model": "auto",
                        "messages": [{"role": "user", "content": "Handle truncation"}],
                        "max_tokens": 32,
                    },
                )
    finally:
        stop_event.set()
        raw_sock.close()
        thread.join(timeout=2.0)

    assert status == 200
    assert body["choices"][0]["message"]["content"] == "Recovered after IncompleteRead"
    assert headers["x-cost-router-selected-tier"] == "cloud-frontier"
    assert headers["x-cost-router-escalated"] == "true"
    assert headers["x-cost-router-attempts"] == "2"


def test_x_cost_router_attempts_excludes_skipped_optional_tiers(tmp_path: Path) -> None:
    tier1_stub = _StubUpstream(status=503)
    tier3_stub = _StubUpstream(status=200, content="Tier 3 answered")
    ledger_path = tmp_path / "skipped-attempts.ledger.jsonl"

    with (
        _run_stub_upstream(tier1_stub) as tier1_url,
        _run_stub_upstream(tier3_stub) as tier3_url,
    ):
        preset = ProxyPreset(
            schema_version=1,
            name="three-tier-skip",
            title="Three tier with skipped middle",
            description="Tier 1 fails, Tier 2 skipped, Tier 3 succeeds.",
            default_budget_usd=5.0,
            default_max_request_usd=1.0,
            targets=(
                ProxyTarget(
                    tier="local-ollama",
                    provider="ollama",
                    model="local-m",
                    base_url=tier1_url,
                    timeout_s=5.0,
                    local=True,
                    optional=False,
                ),
                ProxyTarget(
                    tier="optional-skipped",
                    provider="openai_compatible",
                    model="skipped-m",
                    base_url="http://127.0.0.1:9/v1",
                    api_key_env="MISSING_OPTIONAL_KEY",
                    timeout_s=5.0,
                    local=False,
                    optional=True,
                ),
                ProxyTarget(
                    tier="cloud-frontier",
                    provider="openai_compatible",
                    model="gpt-5.4",
                    base_url=tier3_url,
                    api_key_env="OPENAI_API_KEY",
                    timeout_s=5.0,
                    local=False,
                    optional=True,
                    rates=TokenRates(input=2.50, cached=0.25, output=15.00, reasoning=15.00),
                ),
            ),
            verification=ProxyVerificationPolicy(),
        )
        service = CostAwareProxyService(
            preset,
            ledger=ProxyJsonlLedger(ledger_path),
            env={"OPENAI_API_KEY": "dummy-test-key"},
        )
        with _run_proxy_server(service) as base_url:
            status, headers, _body = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Count executed only"}],
                    "max_tokens": 32,
                },
            )

    assert status == 200
    assert headers["x-cost-router-attempts"] == "2"  # Excludes optional-skipped!
    assert headers["x-cost-router-escalated"] == "true"
    rec = ProxyJsonlLedger(ledger_path).read_all()[0]
    assert [a["status"] for a in rec.attempts] == ["escalated", "skipped", "accepted"]
    assert verify_proxy_ledger(ledger_path).ok is True


def test_http_framing_guards_prevent_smuggling_and_enforce_body_limit() -> None:
    preset = load_proxy_preset("local-offline-only")
    service = CostAwareProxyService(preset, env={})
    server = make_proxy_server("127.0.0.1", 0, service=service)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        smuggled_tail = b"GET /v1/models HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n"

        # 1. Transfer-Encoding: chunked -> 501 + connection close (no smuggled reply).
        st1, hdr1, raw1, closed1 = _raw_http_exchange(
            "127.0.0.1",
            port,
            (
                b"POST /v1/chat/completions HTTP/1.1\r\n"
                b"Host: 127.0.0.1\r\n"
                b"Content-Type: application/json\r\n"
                b"Transfer-Encoding: chunked\r\n\r\n"
                b"0\r\n\r\n"
            )
            + smuggled_tail,
        )
        assert st1 == 501
        assert hdr1.get("connection", "").lower() == "close"
        assert closed1 is True
        assert json.loads(raw1.decode("utf-8"))["error"]["code"] == "unsupported_transfer_encoding"
        assert b"HTTP/1.1 200" not in raw1

        # 2. Duplicate Content-Length -> 400 + connection close (no request smuggling).
        st2, hdr2, raw2, closed2 = _raw_http_exchange(
            "127.0.0.1",
            port,
            (
                b"POST /v1/chat/completions HTTP/1.1\r\n"
                b"Host: 127.0.0.1\r\n"
                b"Content-Type: application/json\r\n"
                b"Content-Length: 2\r\n"
                b"Content-Length: 20\r\n\r\n{}"
            )
            + smuggled_tail,
        )
        assert st2 == 400
        assert hdr2.get("connection", "").lower() == "close"
        assert closed2 is True
        assert json.loads(raw2.decode("utf-8"))["error"]["code"] == "invalid_content_length"
        assert b"HTTP/1.1 200" not in raw2

        # 3. Invalid Content-Length values (-5, +5, non-digit) -> 400 + connection close.
        for bad_cl in (b"-5", b"+5", b"abc"):
            st3, hdr3, raw3, closed3 = _raw_http_exchange(
                "127.0.0.1",
                port,
                (
                    b"POST /v1/chat/completions HTTP/1.1\r\n"
                    b"Host: 127.0.0.1\r\n"
                    b"Content-Type: application/json\r\n"
                    b"Content-Length: " + bad_cl + b"\r\n\r\n"
                )
                + smuggled_tail,
            )
            assert st3 == 400
            assert hdr3.get("connection", "").lower() == "close"
            assert closed3 is True
            assert json.loads(raw3.decode("utf-8"))["error"]["code"] == "invalid_content_length"
            assert b"HTTP/1.1 200" not in raw3

        # 4. Oversized Content-Length (> MAX_REQUEST_BODY_BYTES) -> 413 + connection close.
        oversized = str(MAX_REQUEST_BODY_BYTES + 1).encode("ascii")
        st4, hdr4, raw4, closed4 = _raw_http_exchange(
            "127.0.0.1",
            port,
            b"POST /v1/chat/completions HTTP/1.1\r\n"
            b"Host: 127.0.0.1\r\n"
            b"Content-Type: application/json\r\n"
            b"Content-Length: " + oversized + b"\r\n\r\n",
        )
        assert st4 == 413
        assert hdr4.get("connection", "").lower() == "close"
        assert closed4 is True
        assert json.loads(raw4.decode("utf-8"))["error"]["code"] == "payload_too_large"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)


def test_csrf_content_type_origin_and_dns_rebinding_host_guards() -> None:
    local_stub = _StubUpstream(status=200, content="Loopback ok")
    with _run_stub_upstream(local_stub) as tier1_url:
        preset = replace(
            load_proxy_preset("local-offline-only"),
            targets=(
                replace(load_proxy_preset("local-offline-only").targets[0], base_url=tier1_url),
            ),
        )
        service = CostAwareProxyService(preset, env={})
        with _run_proxy_server(service) as base_url:
            # POST with Content-Type: text/plain -> 415 unsupported_media_type.
            st_ct, _h_ct, body_ct = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
                headers={"Content-Type": "text/plain"},
            )
            assert st_ct == 415
            assert body_ct["error"]["code"] == "unsupported_media_type"

            # POST with Content-Type: application/json; charset=utf-8 -> 200.
            st_ok, _h_ok, _body_ok = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
                headers={"Content-Type": "application/json; charset=utf-8"},
            )
            assert st_ok == 200

            # Cross-origin Origin header -> 403 forbidden_origin.
            st_orig, _h_orig, body_orig = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
                headers={"Origin": "https://evil.example"},
            )
            assert st_orig == 403
            assert body_orig["error"]["code"] == "forbidden_origin"

            # Origin: null (sandboxed iframe / file://) -> 403 forbidden_origin.
            st_null, _h_null, body_null = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
                headers={"Origin": "null"},
            )
            assert st_null == 403
            assert body_null["error"]["code"] == "forbidden_origin"

            # Loopback Origin is permitted.
            st_loop_orig, _h, _b = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
                headers={"Origin": "http://localhost:3000"},
            )
            assert st_loop_orig == 200

            # DNS-rebinding Host header over raw socket -> 403 forbidden_host.
            port = int(base_url.rsplit(":", 1)[1])
            st_host, _h_host, raw_host, _closed = _raw_http_exchange(
                "127.0.0.1",
                port,
                b"GET /v1/models HTTP/1.1\r\n"
                b"Host: rebind.attacker.example:8787\r\n"
                b"Connection: close\r\n\r\n",
            )
            assert st_host == 403
            assert json.loads(raw_host.decode("utf-8"))["error"]["code"] == "forbidden_host"

            # IPv6 loopback Host header [::1]:8787 is allowed.
            st_v6, _h_v6, _raw_v6, _closed_v6 = _raw_http_exchange(
                "127.0.0.1",
                port,
                b"GET /v1/models HTTP/1.1\r\n"
                b"Host: [::1]:8787\r\n"
                b"Connection: close\r\n\r\n",
            )
            assert st_v6 == 200


def test_bearer_auth_token_protects_v1_and_exempts_healthz() -> None:
    local_stub = _StubUpstream(status=200, content="Authenticated reply")
    token = "proxy-bearer-auth-secret-99"
    with _run_stub_upstream(local_stub) as tier1_url:
        preset = replace(
            load_proxy_preset("local-offline-only"),
            targets=(
                replace(load_proxy_preset("local-offline-only").targets[0], base_url=tier1_url),
            ),
        )
        service = CostAwareProxyService(preset, env={}, auth_token=token)
        with _run_proxy_server(service) as base_url:
            # /healthz is exempt from auth.
            h_status, _, h_body = _http_request("GET", f"{base_url}/healthz")
            assert h_status == 200
            assert h_body["status"] == "ok"

            # /v1/* without Authorization header -> 401 unauthorized.
            for method, path, payload in (
                ("GET", "/v1/models", None),
                ("GET", "/v1/budget", None),
                (
                    "POST",
                    "/v1/chat/completions",
                    {"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
                ),
            ):
                st, _hdr, body = _http_request(method, f"{base_url}{path}", payload)
                assert st == 401
                assert body["error"]["code"] == "unauthorized"

            # Wrong bearer token -> 401 unauthorized.
            st_wrong, _, body_wrong = _http_request(
                "GET",
                f"{base_url}/v1/models",
                headers={"Authorization": "Bearer wrong-token"},
            )
            assert st_wrong == 401
            assert body_wrong["error"]["code"] == "unauthorized"

            # Correct bearer token -> 200 on all /v1/* endpoints.
            auth_hdr = {"Authorization": f"Bearer {token}"}
            st_models, _, _ = _http_request("GET", f"{base_url}/v1/models", headers=auth_hdr)
            assert st_models == 200
            st_budget, _, _ = _http_request("GET", f"{base_url}/v1/budget", headers=auth_hdr)
            assert st_budget == 200
            st_chat, _, chat_body = _http_request(
                "POST",
                f"{base_url}/v1/chat/completions",
                {"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
                headers=auth_hdr,
            )
            assert st_chat == 200
            assert chat_body["choices"][0]["message"]["content"] == "Authenticated reply"


def test_cli_proxy_auth_token_env_validation_and_forwarding(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv("COST_ROUTER_TEST_PROXY_TOKEN", raising=False)
    code_missing = cli.main(
        [
            "proxy",
            "--preset",
            "local-offline-only",
            "--auth-token-env",
            "COST_ROUTER_TEST_PROXY_TOKEN",
        ]
    )
    assert code_missing == 1
    assert "unset or empty" in capsys.readouterr().out

    captured: dict[str, Any] = {}

    def _fake_serve_proxy(**kwargs: Any) -> int:
        captured.update(kwargs)
        return 0

    monkeypatch.setenv("COST_ROUTER_TEST_PROXY_TOKEN", "cli-resolved-bearer-token")
    monkeypatch.setattr(proxy_mod, "serve_proxy", _fake_serve_proxy)
    code_ok = cli.main(
        [
            "proxy",
            "--preset",
            "local-offline-only",
            "--host",
            "0.0.0.0",
            "--allow-remote-host",
            "--auth-token-env",
            "COST_ROUTER_TEST_PROXY_TOKEN",
        ]
    )
    assert code_ok == 0
    assert captured["host"] == "0.0.0.0"
    assert captured["allow_remote_host"] is True
    assert captured["auth_token"] == "cli-resolved-bearer-token"

