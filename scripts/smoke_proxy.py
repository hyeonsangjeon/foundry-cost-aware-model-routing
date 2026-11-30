#!/usr/bin/env python3
"""Offline, zero-key smoke runner for the drop-in OpenAI-compatible routing proxy.

Exercises all bundled local-first cascade presets purely over ephemeral loopback
HTTP stubs with zero external network calls and zero API credentials:

1. ``ollama-to-frontier`` via ``run_proxy_smoke`` (local hit, invalid-JSON
   escalation, pre-call HTTP 429 budget gate with zero leaked calls, ledger).
2. ``mlx-to-frontier`` via ``run_proxy_smoke`` (same end-to-end contract for
   Apple Silicon MLX local-first routing).
3. ``local-offline-only`` preset contract (``default_budget_usd == 0.0``,
   zero-key targets, ``/healthz`` + ``/v1/models`` + ``/v1/budget`` checks,
   local Tier-1 hit, local Tier-1 -> Tier-2 offline cascade, and hash-chained
   ledger verification).

Run standalone::

    python scripts/smoke_proxy.py
    python scripts/smoke_proxy.py --json

Exits 0 when every check passes and 1 on any failure.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC_DIR = str(_REPO_ROOT / "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from router.ledger.proxy import ProxyJsonlLedger, verify_proxy_ledger  # noqa: E402
from router.proxy import (  # noqa: E402
    CostAwareProxyService,
    make_proxy_server,
    run_proxy_smoke,
)
from router.proxy_config import list_builtin_presets, load_proxy_preset  # noqa: E402

_EXPECTED_PRESETS: tuple[str, ...] = (
    "ollama-to-frontier",
    "mlx-to-frontier",
    "local-offline-only",
)
_MAX_ERROR_BODY_BYTES = 8192


class _LoopbackStubState:
    """Thread-safe stub responder and request recorder for local-offline-only."""

    def __init__(self, *, tier: str) -> None:
        self.tier = tier
        self._lock = threading.Lock()
        self.mode = "ok"
        self.requests: list[dict[str, Any]] = []

    def set_mode(self, mode: str) -> None:
        with self._lock:
            self.mode = mode

    def snapshot(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self.requests)

    def handle_post(
        self,
        body: dict[str, Any],
        headers: dict[str, str],
    ) -> tuple[int, dict[str, Any]]:
        with self._lock:
            self.requests.append({"body": body, "headers": headers})
            mode = self.mode
            call_num = len(self.requests)

        model = str(body.get("model") or f"{self.tier}-model")
        if mode == "invalid_json":
            content = "not valid json"
            usage = {"prompt_tokens": 24, "completion_tokens": 6, "total_tokens": 30}
        elif self.tier == "local-strong":
            content = json.dumps({"ok": True, "tier": "local-strong"})
            usage = {"prompt_tokens": 40, "completion_tokens": 18, "total_tokens": 58}
        else:
            content = "Offline local-fast answer: 2 + 2 = 4."
            usage = {"prompt_tokens": 18, "completion_tokens": 10, "total_tokens": 28}

        return 200, {
            "id": f"chatcmpl-{self.tier}-{call_num}",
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


def _make_local_stub_server(state: _LoopbackStubState) -> ThreadingHTTPServer:
    class _StubHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_POST(self) -> None:  # noqa: N802
            raw_length = self.headers.get("Content-Length")
            length = int(raw_length) if raw_length else 0
            raw_body = self.rfile.read(length) if length > 0 else b"{}"
            parsed = json.loads(raw_body.decode("utf-8")) if raw_body else {}
            req_headers = {k.lower(): v for k, v in self.headers.items()}
            status, payload = state.handle_post(
                parsed if isinstance(parsed, dict) else {},
                req_headers,
            )
            encoded = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, *args: Any) -> None:  # noqa: D401
            """Silence default stderr request logging."""

    return ThreadingHTTPServer(("127.0.0.1", 0), _StubHandler)


def _start_server(server: ThreadingHTTPServer) -> threading.Thread:
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return thread


def _loopback_request_json(
    method: str,
    url: str,
    payload: dict[str, Any] | None = None,
) -> tuple[int, dict[str, str], dict[str, Any]]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=10.0) as response:
            status = int(response.status)
            resp_headers = {k.lower(): v for k, v in response.headers.items()}
            body = json.loads(response.read().decode("utf-8"))
            return status, resp_headers, body
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read(_MAX_ERROR_BODY_BYTES).decode("utf-8", errors="replace")
            resp_headers = {k.lower(): v for k, v in exc.headers.items()}
            body = json.loads(raw) if raw else {}
            return int(exc.code), resp_headers, body
        finally:
            with contextlib.suppress(OSError):
                exc.close()


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def _check_frontier_preset(preset_name: str, *, expected_tier1: str) -> dict[str, Any]:
    report = run_proxy_smoke(preset_name=preset_name)
    _require(report.get("ok") is True, f"{preset_name}: smoke returned ok={report.get('ok')!r}")
    _require(
        report.get("preset") == preset_name,
        f"{preset_name}: unexpected preset field {report.get('preset')!r}",
    )
    _require(report.get("measured") is False, f"{preset_name}: expected measured=False")

    scenarios = report["scenarios"]
    s1 = scenarios["local_tier1_hit"]
    s2 = scenarios["tier1_to_frontier_escalation"]
    s3 = scenarios["budget_gate_block"]
    ledger = report["ledger"]

    _require(s1["http_status"] == 200, f"{preset_name}: scenario 1 HTTP {s1['http_status']}")
    _require(
        s1["selected_tier"] == expected_tier1,
        f"{preset_name}: scenario 1 tier {s1['selected_tier']!r} != {expected_tier1!r}",
    )
    _require(s1["escalated"] is False, f"{preset_name}: scenario 1 unexpectedly escalated")
    _require(s1["cost_usd"] == 0.0, f"{preset_name}: scenario 1 cost {s1['cost_usd']} != 0.0")
    _require(s1["frontier_calls"] == 0, f"{preset_name}: scenario 1 leaked frontier call")

    _require(s2["http_status"] == 200, f"{preset_name}: scenario 2 HTTP {s2['http_status']}")
    _require(s2["escalated"] is True, f"{preset_name}: scenario 2 did not escalate")
    _require(s2["frontier_calls"] == 1, f"{preset_name}: scenario 2 frontier calls != 1")
    _require(s2["cost_usd"] > 0.0, f"{preset_name}: scenario 2 expected positive escalation cost")

    _require(s3["http_status"] == 429, f"{preset_name}: scenario 3 HTTP {s3['http_status']}")
    _require(
        s3["error_type"] == "budget_exceeded",
        f"{preset_name}: scenario 3 error_type={s3['error_type']!r}",
    )
    _require(
        s3["frontier_calls_after"] == s3["frontier_calls_before"],
        f"{preset_name}: scenario 3 leaked frontier call past budget gate",
    )

    _require(ledger.get("ok") is True, f"{preset_name}: ledger verification failed: {ledger}")
    _require(ledger.get("chain_ok") is True, f"{preset_name}: ledger chain_ok is False")
    _require(ledger.get("cost_replay_ok") is True, f"{preset_name}: ledger cost_replay_ok is False")
    _require(ledger.get("records", 0) >= 3, f"{preset_name}: expected >=3 ledger records")
    _require(ledger.get("budget_blocked", 0) >= 1, f"{preset_name}: expected >=1 blocked record")

    summary = f"{s1['selected_tier']} -> {s2['selected_tier']}; 429 gate (0 leaked)"
    ledger_note = f"{ledger['records']} records, chain=ok"
    return {
        "preset": preset_name,
        "ok": True,
        "summary": summary,
        "ledger_note": ledger_note,
        "report": report,
    }


def _check_local_offline_only() -> dict[str, Any]:
    preset = load_proxy_preset("local-offline-only")
    _require(preset.name == "local-offline-only", f"unexpected preset name {preset.name!r}")
    _require(
        preset.default_budget_usd == 0.0,
        f"local-offline-only expected default_budget_usd == 0.0, got {preset.default_budget_usd!r}",
    )
    _require(
        preset.default_max_request_usd == 0.0,
        "local-offline-only expected default_max_request_usd == 0.0, "
        f"got {preset.default_max_request_usd!r}",
    )
    _require(
        len(preset.targets) == 2,
        f"local-offline-only expected 2 targets, got {len(preset.targets)}",
    )
    tier1_target, tier2_target = preset.targets
    _require(tier1_target.tier == "local-fast", f"unexpected tier 1 {tier1_target.tier!r}")
    _require(tier2_target.tier == "local-strong", f"unexpected tier 2 {tier2_target.tier!r}")
    for target in preset.targets:
        _require(target.local is True, f"target {target.tier!r} must have local=True")
        _require(target.api_key_env is None, f"target {target.tier!r} must require zero API key")
        _require(
            target.rates.input == 0.0
            and target.rates.cached == 0.0
            and target.rates.output == 0.0
            and target.rates.reasoning == 0.0,
            f"target {target.tier!r} must have zero token rates",
        )

    tier1_state = _LoopbackStubState(tier="local-fast")
    tier2_state = _LoopbackStubState(tier="local-strong")
    servers: list[tuple[ThreadingHTTPServer, threading.Thread]] = []

    with tempfile.TemporaryDirectory(prefix="cost-router-offline-smoke-") as tmp_name:
        ledger_path = Path(tmp_name) / "local-offline-only.ledger.jsonl"
        try:
            tier1_server = _make_local_stub_server(tier1_state)
            servers.append((tier1_server, _start_server(tier1_server)))
            tier2_server = _make_local_stub_server(tier2_state)
            servers.append((tier2_server, _start_server(tier2_server)))

            tier1_url = f"http://127.0.0.1:{tier1_server.server_address[1]}/v1"
            tier2_url = f"http://127.0.0.1:{tier2_server.server_address[1]}/v1"

            smoke_env: dict[str, str] = {}
            if tier1_target.base_url_env:
                smoke_env[tier1_target.base_url_env] = tier1_url
            if tier2_target.base_url_env:
                smoke_env[tier2_target.base_url_env] = tier2_url

            ledger = ProxyJsonlLedger(ledger_path)
            # Omit budget_gate so CostAwareProxyService applies preset defaults ($0.00).
            service = CostAwareProxyService(
                preset,
                budget_gate=None,
                ledger=ledger,
                transport=None,
                env=smoke_env,
                measured=False,
            )
            proxy_server = make_proxy_server("127.0.0.1", 0, service=service)
            servers.append((proxy_server, _start_server(proxy_server)))
            base_url = f"http://127.0.0.1:{proxy_server.server_address[1]}"

            # Endpoint checks: /healthz, /v1/models, /v1/budget.
            hz_status, _hz_headers, hz_body = _loopback_request_json("GET", f"{base_url}/healthz")
            _require(hz_status == 200, f"/healthz returned HTTP {hz_status}")
            _require(hz_body.get("preset") == "local-offline-only", f"/healthz preset: {hz_body}")
            _require(
                hz_body.get("budget", {}).get("cap_usd") == 0.0,
                f"/healthz expected cap_usd == 0.0: {hz_body}",
            )

            models_status, _m_headers, models_body = _loopback_request_json(
                "GET", f"{base_url}/v1/models"
            )
            _require(models_status == 200, f"/v1/models returned HTTP {models_status}")
            model_ids = {
                entry.get("id")
                for entry in models_body.get("data", [])
                if isinstance(entry, dict)
            }
            _require(
                {"local-fast", "local-strong"}.issubset(model_ids),
                f"/v1/models missing local tiers: {sorted(x for x in model_ids if x)}",
            )

            budget_status, _b_headers, budget_body = _loopback_request_json(
                "GET", f"{base_url}/v1/budget"
            )
            _require(budget_status == 200, f"/v1/budget returned HTTP {budget_status}")
            _require(budget_body.get("cap_usd") == 0.0, f"/v1/budget cap_usd != 0.0: {budget_body}")

            # Scenario 1: Local Tier-1 clean hit ($0.00, 0 Tier-2 calls).
            tier1_state.set_mode("ok")
            s1_status, s1_headers, _s1_body = _loopback_request_json(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "What is 2 + 2?"}],
                    "max_tokens": 64,
                },
            )
            s1_cost = float(s1_headers.get("x-cost-router-estimated-cost-usd", "-1"))
            _require(s1_status == 200, f"local-offline-only scenario 1 HTTP {s1_status}")
            _require(
                s1_headers.get("x-cost-router-selected-tier") == "local-fast",
                f"scenario 1 selected tier {s1_headers.get('x-cost-router-selected-tier')!r}",
            )
            _require(
                s1_headers.get("x-cost-router-escalated") == "false",
                "scenario 1 unexpectedly escalated",
            )
            _require(s1_cost == 0.0, f"scenario 1 expected $0.00 cost, got {s1_cost}")
            _require(len(tier2_state.snapshot()) == 0, "scenario 1 unexpectedly called tier 2")

            # Scenario 2: Tier-1 invalid JSON -> Tier-2 offline cascade ($0.00).
            tier1_state.set_mode("invalid_json")
            s2_status, s2_headers, s2_body = _loopback_request_json(
                "POST",
                f"{base_url}/v1/chat/completions",
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Return JSON with ok=true."}],
                    "response_format": {"type": "json_object"},
                    "max_tokens": 64,
                },
            )
            s2_cost = float(s2_headers.get("x-cost-router-estimated-cost-usd", "-1"))
            _require(s2_status == 200, f"local-offline-only scenario 2 HTTP {s2_status}")
            _require(
                s2_headers.get("x-cost-router-selected-tier") == "local-strong",
                f"scenario 2 selected tier {s2_headers.get('x-cost-router-selected-tier')!r}",
            )
            _require(
                s2_headers.get("x-cost-router-escalated") == "true",
                "scenario 2 expected escalation to local-strong",
            )
            _require(s2_cost == 0.0, f"scenario 2 expected $0.00 cost, got {s2_cost}")
            s2_content = s2_body["choices"][0]["message"]["content"]
            s2_parsed = json.loads(s2_content)
            _require(
                s2_parsed.get("ok") is True and s2_parsed.get("tier") == "local-strong",
                f"scenario 2 unexpected JSON payload: {s2_parsed!r}",
            )

            # Confirm zero auth headers were ever sent to either local stub.
            tier1_reqs = tier1_state.snapshot()
            tier2_reqs = tier2_state.snapshot()
            _require(len(tier1_reqs) == 2, f"expected 2 tier-1 calls, got {len(tier1_reqs)}")
            _require(len(tier2_reqs) == 1, f"expected 1 tier-2 call, got {len(tier2_reqs)}")
            for req in (*tier1_reqs, *tier2_reqs):
                hdrs = req["headers"]
                _require(
                    "authorization" not in hdrs and "api-key" not in hdrs,
                    "local-offline-only must not transmit auth headers",
                )

            # Hash-chained ledger verification.
            verification = verify_proxy_ledger(ledger_path)
            _require(
                verification.ok,
                f"local-offline-only ledger verification failed: {verification.to_dict()}",
            )
            _require(
                verification.records == 2,
                f"expected 2 ledger records, got {verification.records}",
            )
            _require(
                verification.escalated == 1,
                f"expected 1 escalated record, got {verification.escalated}",
            )
            _require(
                verification.total_cost_usd == 0.0,
                f"expected $0.00 ledger total cost, got {verification.total_cost_usd}",
            )
            records = ledger.read_all()
            _require(records[0].previous_hash is None, "first ledger record must start chain")
            _require(
                records[1].previous_hash == records[0].record_hash,
                "second ledger record must link to first record_hash",
            )
            _require(
                all(rec.labels.get("measured") is False for rec in records),
                "smoke ledger records must carry measured=false",
            )

            report = {
                "ok": True,
                "preset": preset.name,
                "measured": False,
                "default_budget_usd": preset.default_budget_usd,
                "default_max_request_usd": preset.default_max_request_usd,
                "zero_key_verified": True,
                "endpoints": {
                    "healthz_status": hz_status,
                    "models_status": models_status,
                    "budget_status": budget_status,
                },
                "scenarios": {
                    "local_tier1_hit": {
                        "http_status": s1_status,
                        "selected_tier": s1_headers.get("x-cost-router-selected-tier"),
                        "selected_model": s1_headers.get("x-cost-router-selected-model"),
                        "escalated": False,
                        "cost_usd": s1_cost,
                        "tier2_calls": 0,
                    },
                    "local_tier1_to_tier2_cascade": {
                        "http_status": s2_status,
                        "selected_tier": s2_headers.get("x-cost-router-selected-tier"),
                        "selected_model": s2_headers.get("x-cost-router-selected-model"),
                        "escalated": True,
                        "cost_usd": s2_cost,
                        "tier1_calls": len(tier1_reqs),
                        "tier2_calls": len(tier2_reqs),
                    },
                },
                "ledger": verification.to_dict(),
            }
            return {
                "preset": preset.name,
                "ok": True,
                "summary": "budget=$0.00; local-fast -> local-strong ($0.00, 0-key)",
                "ledger_note": f"{verification.records} records, chain=ok",
                "report": report,
            }
        finally:
            for srv, thread in reversed(servers):
                srv.shutdown()
                srv.server_close()
                thread.join(timeout=2.0)


def run_all_checks() -> dict[str, Any]:
    """Execute all offline proxy preset smoke checks and collect structured results."""

    bundled = set(list_builtin_presets())
    missing = [name for name in _EXPECTED_PRESETS if name not in bundled]

    plan: list[tuple[str, Callable[[], dict[str, Any]]]] = [
        (
            "ollama-to-frontier",
            lambda: _check_frontier_preset("ollama-to-frontier", expected_tier1="local-ollama"),
        ),
        (
            "mlx-to-frontier",
            lambda: _check_frontier_preset("mlx-to-frontier", expected_tier1="local-mlx"),
        ),
        ("local-offline-only", _check_local_offline_only),
    ]

    checks: list[dict[str, Any]] = []
    for preset_name, fn in plan:
        try:
            checks.append(fn())
        except Exception as exc:  # noqa: BLE001 - report every preset failure cleanly
            checks.append(
                {
                    "preset": preset_name,
                    "ok": False,
                    "summary": str(exc),
                    "ledger_note": "n/a",
                    "error": str(exc),
                }
            )

    passed = sum(1 for item in checks if item["ok"])
    all_ok = (not missing) and (passed == len(checks))
    result: dict[str, Any] = {
        "ok": all_ok,
        "measured": False,
        "bundled_presets": sorted(bundled),
        "missing_presets": missing,
        "passed": passed,
        "total": len(checks),
        "checks": checks,
    }
    return result


def _format_table(result: dict[str, Any]) -> str:
    checks: Sequence[dict[str, Any]] = result["checks"]
    preset_w = max([len("PRESET")] + [len(str(c["preset"])) for c in checks])
    status_w = len("STATUS")
    summary_w = max([len("SUMMARY")] + [len(str(c["summary"])) for c in checks])
    ledger_w = max([len("LEDGER")] + [len(str(c["ledger_note"])) for c in checks])

    lines = [
        "PROXY SMOKE (offline, zero-key, measured=false)",
        f"{'PRESET':<{preset_w}}  {'STATUS':<{status_w}}  {'SUMMARY':<{summary_w}}  LEDGER",
        f"{'-' * preset_w}  {'-' * status_w}  {'-' * summary_w}  {'-' * ledger_w}",
    ]
    for item in checks:
        status = "PASS" if item["ok"] else "FAIL"
        lines.append(
            f"{item['preset']:<{preset_w}}  {status:<{status_w}}  "
            f"{item['summary']:<{summary_w}}  {item['ledger_note']}"
        )
    if result["missing_presets"]:
        missing_str = ", ".join(result["missing_presets"])
        lines.append(f"MISSING BUNDLED PRESETS: {missing_str}")
    verdict = "PASS" if result["ok"] else "FAIL"
    lines.append(f"\nPROXY SMOKE: {verdict} ({result['passed']}/{result['total']} presets)")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run offline zero-key smoke checks for all bundled proxy presets.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON instead of the PASS/FAIL summary table.",
    )
    args = parser.parse_args(argv)

    result = run_all_checks()
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(_format_table(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
