"""Tests for the canonical, hash-chained proxy audit ledger (:mod:`router.ledger.proxy`)."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from router.ledger.proxy import (
    PROXY_LEDGER_SCHEMA_VERSION,
    ProxyJsonlLedger,
    ProxyLedgerRecord,
    verify_proxy_ledger,
    verify_proxy_records,
)
from router.ledger.record import canonical_json, stable_hash
from router.pricing import PricingTable, TokenRates
from router.proxy import CostAwareProxyService, UpstreamResult
from router.proxy_budget import BudgetExceededError, ProxyBudgetGate
from router.proxy_config import load_proxy_preset

CAPTURED_AT = "2026-11-30T05:00:00Z"


def _pricing() -> PricingTable:
    zero = TokenRates(input=0.0, cached=0.0, output=0.0, reasoning=0.0)
    frontier = TokenRates(input=2.50, cached=0.25, output=15.00, reasoning=15.00)
    return PricingTable(
        models={"qwen2.5-coder:7b": zero, "gpt-5.4": frontier},
        default=zero,
        version=1,
        currency="USD",
    )


def _request_hash(label: str) -> str:
    return stable_hash({"prompt_id": label})


def _local_hit_record(request_id: str = "req-local-01") -> ProxyLedgerRecord:
    pricing = _pricing()
    return ProxyLedgerRecord.build(
        captured_at=CAPTURED_AT,
        request_id=request_id,
        request_hash=_request_hash(request_id),
        preset_name="ollama-to-frontier",
        requested_model="gpt-4o",
        budget_gate={
            "allowed": True,
            "reserved_usd": 0.0,
            "spent_before_usd": 0.0,
            "budget_cap_usd": 5.0,
            "remaining_after_usd": 5.0,
            "reason": None,
        },
        attempts=[
            {
                "tier": "local-ollama",
                "provider": "ollama",
                "model": "qwen2.5-coder:7b",
                "status": "accepted",
                "http_status": 200,
                "latency_ms": 14.2,
                "usage": {"input": 40, "cached": 0, "output": 20, "reasoning": 0},
                "cost_usd": 0.0,
                "reason": None,
            }
        ],
        selected_tier="local-ollama",
        selected_model="qwen2.5-coder:7b",
        escalated=False,
        pricing=pricing,
        labels={"measured": True, "provenance": "proxy_live"},
    )


def _escalated_record(request_id: str = "req-esc-02") -> ProxyLedgerRecord:
    pricing = _pricing()
    frontier_usage = {"input": 1000, "cached": 0, "output": 500, "reasoning": 0}
    # (1000 * 2.50 + 500 * 15.00) / 1_000_000 = 0.010000
    frontier_cost = pricing.cost_usd("gpt-5.4", frontier_usage)
    return ProxyLedgerRecord.build(
        captured_at=CAPTURED_AT,
        request_id=request_id,
        request_hash=_request_hash(request_id),
        preset_name="ollama-to-frontier",
        requested_model="auto",
        budget_gate={
            "allowed": True,
            "reserved_usd": 0.016,
            "spent_before_usd": 0.0,
            "budget_cap_usd": 5.0,
            "remaining_after_usd": 4.99,
            "reason": None,
        },
        attempts=[
            {
                "tier": "local-ollama",
                "provider": "ollama",
                "model": "qwen2.5-coder:7b",
                "status": "escalated",
                "http_status": 503,
                "latency_ms": 8.5,
                "usage": {"input": 0, "cached": 0, "output": 0, "reasoning": 0},
                "cost_usd": 0.0,
                "reason": "http_503",
            },
            {
                "tier": "cloud-frontier",
                "provider": "openai_compatible",
                "model": "gpt-5.4",
                "status": "accepted",
                "http_status": 200,
                "latency_ms": 142.0,
                "usage": frontier_usage,
                "cost_usd": frontier_cost,
                "reason": None,
            },
        ],
        selected_tier="cloud-frontier",
        selected_model="gpt-5.4",
        escalated=True,
        pricing=pricing,
        labels={"measured": True, "provenance": "proxy_live"},
    )


def _budget_blocked_record(request_id: str = "req-blocked-03") -> ProxyLedgerRecord:
    pricing = _pricing()
    return ProxyLedgerRecord.build(
        captured_at=CAPTURED_AT,
        request_id=request_id,
        request_hash=_request_hash(request_id),
        preset_name="ollama-to-frontier",
        requested_model="auto",
        budget_gate={
            "allowed": False,
            "reserved_usd": 0.025,
            "spent_before_usd": 0.01,
            "budget_cap_usd": 0.02,
            "remaining_after_usd": 0.01,
            "reason": "max_budget_usd_exceeded",
        },
        attempts=[
            {
                "tier": "local-ollama",
                "provider": "ollama",
                "model": "qwen2.5-coder:7b",
                "status": "escalated",
                "http_status": 503,
                "latency_ms": 5.1,
                "usage": {"input": 0, "cached": 0, "output": 0, "reasoning": 0},
                "cost_usd": 0.0,
                "reason": "http_503",
            }
        ],
        selected_tier=None,
        selected_model=None,
        escalated=False,
        pricing=pricing,
        labels={"measured": True, "provenance": "proxy_live"},
    )


def _flip_hex_char(digest: str) -> str:
    replacement = "1" if digest[0] != "1" else "2"
    return replacement + digest[1:]


def _write_lines(path: Path, dicts: list[dict[str, Any]]) -> None:
    path.write_text(
        "".join(f"{canonical_json(item)}\n" for item in dicts),
        encoding="utf-8",
    )


# -- hash-chain linking and full verification --------------------------------


def test_hash_chain_links_multiple_records_and_verifies(tmp_path: Path) -> None:
    ledger_path = tmp_path / "proxy.ledger.jsonl"
    ledger = ProxyJsonlLedger(ledger_path)

    r1 = ledger.append(_local_hit_record())
    r2, r3 = ledger.append_many([_escalated_record(), _budget_blocked_record()])

    assert r1.schema_version == PROXY_LEDGER_SCHEMA_VERSION
    assert r1.previous_hash is None
    assert r2.previous_hash == r1.record_hash
    assert r3.previous_hash == r2.record_hash
    assert len({r1.record_hash, r2.record_hash, r3.record_hash}) == 3

    stored = list(ledger.iter_records())
    assert [rec.request_id for rec in stored] == [
        "req-local-01",
        "req-esc-02",
        "req-blocked-03",
    ]

    report = verify_proxy_ledger(ledger_path)
    assert report.ok is True
    assert report.chain_ok is True
    assert report.cost_replay_ok is True
    assert report.records == 3
    assert report.total_cost_usd == pytest.approx(0.01, abs=1e-6)
    assert report.escalated == 1
    assert report.budget_blocked == 1
    assert report.issues == ()

    as_dict = report.to_dict()
    assert as_dict["ok"] is True
    assert as_dict["records"] == 3
    assert as_dict["escalated"] == 1
    assert as_dict["budget_blocked"] == 1


def test_empty_ledger_file_is_not_ok_and_missing_read_all_is_empty(tmp_path: Path) -> None:
    missing = tmp_path / "not-yet-created.jsonl"
    assert ProxyJsonlLedger(missing).read_all() == []

    empty = tmp_path / "empty.jsonl"
    empty.write_text("", encoding="utf-8")
    report = verify_proxy_ledger(empty)
    assert report.records == 0
    assert report.ok is False


# -- 1-byte tamper detection -------------------------------------------------


def test_tamper_in_record_hash_fails_verification(tmp_path: Path) -> None:
    ledger_path = tmp_path / "tamper-hash.jsonl"
    ledger = ProxyJsonlLedger(ledger_path)
    ledger.append_many([_local_hit_record(), _escalated_record()])

    rows = [json.loads(line) for line in ledger_path.read_text(encoding="utf-8").splitlines()]
    rows[0]["record_hash"] = _flip_hex_char(rows[0]["record_hash"])
    _write_lines(ledger_path, rows)

    report = verify_proxy_ledger(ledger_path)
    assert report.ok is False
    assert report.chain_ok is False
    assert any("record_hash" in issue for issue in report.issues)


def test_tamper_in_total_cost_usd_fails_verification(tmp_path: Path) -> None:
    ledger_path = tmp_path / "tamper-cost.jsonl"
    ledger = ProxyJsonlLedger(ledger_path)
    ledger.append_many([_local_hit_record(), _escalated_record()])

    rows = [json.loads(line) for line in ledger_path.read_text(encoding="utf-8").splitlines()]
    rows[1]["total_cost_usd"] = round(rows[1]["total_cost_usd"] + 0.000001, 6)
    _write_lines(ledger_path, rows)

    report = verify_proxy_ledger(ledger_path)
    assert report.ok is False
    assert report.chain_ok is False
    assert report.issues


def test_tamper_in_previous_hash_breaks_chain_even_if_resealed(tmp_path: Path) -> None:
    ledger_path = tmp_path / "tamper-prev.jsonl"
    ledger = ProxyJsonlLedger(ledger_path)
    first = ledger.append(_local_hit_record())
    second = ledger.append(_escalated_record())

    # Case 1: 1-byte flip in previous_hash without re-sealing.
    rows = [first.to_dict(), second.to_dict()]
    rows[1]["previous_hash"] = _flip_hex_char(rows[1]["previous_hash"])
    _write_lines(ledger_path, rows)

    raw_flip_report = verify_proxy_ledger(ledger_path)
    assert raw_flip_report.ok is False
    assert raw_flip_report.chain_ok is False

    # Case 2: Re-seal record 2 with a forged previous_hash so record 2 self-validates
    # individually, yet chain linking to record 1 fails.
    forged_second = second.with_previous_hash(_flip_hex_char(first.record_hash))
    _write_lines(ledger_path, [first.to_dict(), forged_second.to_dict()])

    resealed_report = verify_proxy_ledger(ledger_path)
    assert resealed_report.ok is False
    assert resealed_report.chain_ok is False
    assert any("previous_hash" in issue for issue in resealed_report.issues)

    # Appending to a tampered ledger must also refuse to extend a broken chain.
    with pytest.raises(ValueError, match="previous_hash"):
        ledger.append(_budget_blocked_record())


# -- cost-replay drift detection ---------------------------------------------


def test_cost_replay_drift_detected_even_when_hash_chain_resealed(tmp_path: Path) -> None:
    ledger_path = tmp_path / "cost-drift.jsonl"
    original = _escalated_record()
    drifted_attempts = [dict(item) for item in original.attempts]
    # Pricing snapshot says 1000 input + 500 output on gpt-5.4 = $0.010000,
    # but the record claims $0.001000 and is freshly re-sealed.
    drifted_attempts[1]["cost_usd"] = 0.001
    drifted = replace(
        original,
        attempts=drifted_attempts,
        total_cost_usd=0.001,
    ).with_previous_hash(None)

    _write_lines(ledger_path, [drifted.to_dict()])

    report = verify_proxy_ledger(ledger_path)
    assert report.chain_ok is True
    assert report.cost_replay_ok is False
    assert report.ok is False
    assert any("cost_usd mismatch" in issue for issue in report.issues)


def test_total_cost_mismatch_against_attempt_sum_fails_cost_replay() -> None:
    original = _escalated_record()
    mismatched_total = replace(original, total_cost_usd=0.05).with_previous_hash(None)

    report = verify_proxy_records([mismatched_total])
    assert report.chain_ok is True
    assert report.cost_replay_ok is False
    assert report.ok is False
    assert any("total_cost_usd mismatch" in issue for issue in report.issues)


# -- corrupt JSON, unknown fields, and schema checks -------------------------


def test_corrupt_json_line_rejected(tmp_path: Path) -> None:
    ledger_path = tmp_path / "corrupt.jsonl"
    ledger = ProxyJsonlLedger(ledger_path)
    ledger.append(_local_hit_record())
    with ledger_path.open("a", encoding="utf-8") as handle:
        handle.write("{corrupt-json-line\n")

    report = verify_proxy_ledger(ledger_path)
    assert report.ok is False
    assert report.chain_ok is False
    assert report.cost_replay_ok is False
    assert report.records == 0
    assert any("invalid proxy ledger JSON" in issue for issue in report.issues)


def test_unknown_fields_rejected_in_from_dict_and_on_disk(tmp_path: Path) -> None:
    payload = _local_hit_record().to_dict()
    payload["unexpected_extra_field"] = "boom"

    with pytest.raises(ValueError, match="unknown proxy ledger fields"):
        ProxyLedgerRecord.from_dict(payload)

    ledger_path = tmp_path / "unknown-field.jsonl"
    _write_lines(ledger_path, [payload])
    report = verify_proxy_ledger(ledger_path)
    assert report.ok is False
    assert report.chain_ok is False
    assert any("unknown proxy ledger fields" in issue for issue in report.issues)


def test_from_dict_rejects_bad_schema_version_and_missing_labels() -> None:
    bad_schema = _local_hit_record().to_dict()
    bad_schema["schema_version"] = 99
    with pytest.raises(ValueError, match="schema version"):
        ProxyLedgerRecord.from_dict(bad_schema)

    missing_measured = _local_hit_record().to_dict()
    del missing_measured["labels"]["measured"]
    with pytest.raises(ValueError, match="measured"):
        ProxyLedgerRecord.from_dict(missing_measured)


# -- missing file handling ---------------------------------------------------


def test_verify_proxy_ledger_raises_on_missing_file(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist.ledger.jsonl"
    with pytest.raises(FileNotFoundError, match="proxy ledger not found"):
        verify_proxy_ledger(missing)


# -- request privacy ---------------------------------------------------------


def test_request_privacy_stores_only_sha256_hash_not_raw_prompt(tmp_path: Path) -> None:
    record_fields = {f.name for f in ProxyLedgerRecord.__dataclass_fields__.values()}
    assert "request_hash" in record_fields
    assert record_fields.isdisjoint({"messages", "prompt", "content", "raw_request", "response"})

    ledger_path = tmp_path / "privacy.ledger.jsonl"
    ledger = ProxyJsonlLedger(ledger_path)
    preset = load_proxy_preset("local-offline-only")
    sentinel_prompt = "PRIVATE-CUSTOMER-PAYLOAD-SENTINEL-7c91e2a4"

    def _stub_transport(target, payload, env) -> UpstreamResult:
        return UpstreamResult(
            http_status=200,
            payload={
                "id": "chatcmpl-privacy",
                "object": "chat.completion",
                "created": 0,
                "model": target.resolved_model(env),
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "sanitized ok"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 12, "completion_tokens": 4, "total_tokens": 16},
            },
            raw_body="{}",
            latency_ms=3.0,
        )

    service = CostAwareProxyService(
        preset,
        budget_gate=ProxyBudgetGate(max_budget_usd=0.0, max_request_usd=0.0),
        ledger=ledger,
        transport=_stub_transport,
        env={},
        measured=False,
    )
    request_body = {
        "model": "auto",
        "messages": [{"role": "user", "content": sentinel_prompt}],
        "max_tokens": 32,
    }
    res = service.dispatch("POST", "/v1/chat/completions", json.dumps(request_body).encode("utf-8"))
    assert res.status == 200

    raw_text = ledger_path.read_text(encoding="utf-8")
    assert sentinel_prompt not in raw_text
    assert "sanitized ok" not in raw_text

    stored = ledger.read_all()
    assert len(stored) == 1
    expected_hash = stable_hash(
        {
            "requested_model": "auto",
            "messages": request_body["messages"],
            "response_format": None,
            "max_tokens": 32,
        }
    )
    assert stored[0].request_hash == expected_hash
    assert len(stored[0].request_hash) == 64
    assert verify_proxy_ledger(ledger_path).ok is True


# -- hardening regressions (missing pricing model, blank model, budget gate) -


def test_missing_model_in_pricing_snapshot_fails_cost_replay_not_silent_zero(
    tmp_path: Path,
) -> None:
    original = _escalated_record()
    stripped_snapshot = json.loads(json.dumps(original.pricing_snapshot))
    del stripped_snapshot["models"]["gpt-5.4"]

    forged_attempts = [dict(item) for item in original.attempts]
    forged_attempts[1]["cost_usd"] = 0.0
    forged = replace(
        original,
        attempts=forged_attempts,
        total_cost_usd=0.0,
        pricing_snapshot=stripped_snapshot,
        pricing_hash=stable_hash(stripped_snapshot),
    ).with_previous_hash(None)

    report = verify_proxy_records([forged])
    assert report.chain_ok is True
    assert report.cost_replay_ok is False
    assert report.ok is False
    assert (
        "record 0 attempt 1 model 'gpt-5.4' is missing from pricing_snapshot" in report.issues
    )

    ledger_path = tmp_path / "missing-model.jsonl"
    _write_lines(ledger_path, [forged.to_dict()])
    disk_report = verify_proxy_ledger(ledger_path)
    assert disk_report.chain_ok is True
    assert disk_report.cost_replay_ok is False
    assert disk_report.ok is False
    assert (
        "record 0 attempt 1 model 'gpt-5.4' is missing from pricing_snapshot"
        in disk_report.issues
    )


@pytest.mark.parametrize("blank_model", ["", "   ", "\t\n"])
def test_blank_attempt_model_rejected_by_validation(blank_model: str) -> None:
    pricing = _pricing()
    with pytest.raises(ValueError, match=r"attempts\[0\]\.model must be a non-empty string"):
        ProxyLedgerRecord.build(
            captured_at=CAPTURED_AT,
            request_id="req-blank-model",
            request_hash=_request_hash("req-blank-model"),
            preset_name="ollama-to-frontier",
            requested_model="auto",
            budget_gate={"allowed": True},
            attempts=[
                {
                    "tier": "local-ollama",
                    "provider": "ollama",
                    "model": blank_model,
                    "status": "accepted",
                    "usage": {"input": 10, "cached": 0, "output": 5, "reasoning": 0},
                    "cost_usd": 0.0,
                }
            ],
            selected_tier="local-ollama",
            selected_model=None,
            escalated=False,
            pricing=pricing,
            labels={"measured": True, "provenance": "proxy_live"},
        )

    payload = _local_hit_record().to_dict()
    payload["attempts"][0]["model"] = blank_model
    with pytest.raises(ValueError, match=r"attempts\[0\]\.model must be a non-empty string"):
        ProxyLedgerRecord.from_dict(payload)


def test_budget_gate_zero_cost_local_tier_never_locked_out_and_tracks_already_spent() -> None:
    gate = ProxyBudgetGate(max_budget_usd=0.10, max_request_usd=0.05)

    # Simulate a prior cloud overshoot beyond max_budget_usd.
    cloud_res = gate.reserve(0.05)
    gate.settle(cloud_res, 0.15)
    assert gate.snapshot().spent_usd == pytest.approx(0.15)
    assert gate.snapshot().remaining_usd == 0.0

    # Free $0.00 local tier must still be admitted even after overshoot and large already_spent.
    local_res = gate.reserve(0.0, already_spent_in_request_usd=0.08)
    assert local_res.reserved_usd == 0.0
    assert local_res.remaining_after_reserve_usd == 0.0
    snap = gate.settle(local_res, 0.0)
    assert snap.blocked_requests == 0

    # Paid tier is still blocked against exhausted cumulative budget.
    with pytest.raises(BudgetExceededError) as cap_exc:
        gate.reserve(0.01)
    assert cap_exc.value.reason == "max_budget_usd_exceeded"

    # Cumulative per-request spend (already_spent + estimated) enforced against max_request_usd.
    fresh = ProxyBudgetGate(max_budget_usd=1.0, max_request_usd=0.10)
    with pytest.raises(BudgetExceededError) as req_exc:
        fresh.reserve(0.05, already_spent_in_request_usd=0.06)
    assert req_exc.value.reason == "max_request_usd_exceeded"
    assert req_exc.value.requested_usd == pytest.approx(0.11)

    ok_res = fresh.reserve(0.04, already_spent_in_request_usd=0.06)
    assert ok_res.reserved_usd == pytest.approx(0.04)

    for bad_already in (-0.01, float("nan"), float("inf"), True):
        with pytest.raises(ValueError, match="already_spent_in_request_usd"):
            fresh.reserve(0.0, already_spent_in_request_usd=bad_already)  # type: ignore[arg-type]
