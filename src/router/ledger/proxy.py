"""Canonical, hash-chained audit ledger for live proxy routing requests."""

from __future__ import annotations

import fcntl
import json
import math
import os
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, fields, replace
from pathlib import Path
from typing import Any

from ..pricing import PricingTable
from .measured import pricing_from_snapshot, pricing_snapshot
from .record import canonical_json, stable_hash

PROXY_LEDGER_SCHEMA_VERSION = 1

_COST_TOLERANCE = 1e-6
_REQUIRED_ATTEMPT_KEYS = frozenset({"tier", "provider", "model", "status", "usage", "cost_usd"})

__all__ = [
    "PROXY_LEDGER_SCHEMA_VERSION",
    "ProxyJsonlLedger",
    "ProxyLedgerRecord",
    "ProxyLedgerVerification",
    "verify_proxy_ledger",
    "verify_proxy_records",
]


def _is_digest(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


def _is_non_negative_number(value: Any) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, int | float)
        and math.isfinite(float(value))
        and float(value) >= 0.0
    )


def _clone_json(value: Any) -> Any:
    return json.loads(json.dumps(value))


@dataclass(frozen=True)
class ProxyLedgerRecord:
    """One self-contained, hash-chained proxy request audit record."""

    schema_version: int
    captured_at: str
    request_id: str
    request_hash: str
    preset_name: str
    requested_model: str
    budget_gate: dict[str, Any]
    attempts: list[dict[str, Any]]
    selected_tier: str | None
    selected_model: str | None
    escalated: bool
    total_cost_usd: float
    pricing_version: int
    pricing_hash: str
    pricing_snapshot: dict[str, Any]
    labels: dict[str, Any]
    previous_hash: str | None
    record_hash: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "captured_at": self.captured_at,
            "request_id": self.request_id,
            "request_hash": self.request_hash,
            "preset_name": self.preset_name,
            "requested_model": self.requested_model,
            "budget_gate": self.budget_gate,
            "attempts": self.attempts,
            "selected_tier": self.selected_tier,
            "selected_model": self.selected_model,
            "escalated": self.escalated,
            "total_cost_usd": self.total_cost_usd,
            "pricing_version": self.pricing_version,
            "pricing_hash": self.pricing_hash,
            "pricing_snapshot": self.pricing_snapshot,
            "labels": self.labels,
            "previous_hash": self.previous_hash,
            "record_hash": self.record_hash,
        }

    def validate(self) -> ProxyLedgerRecord:
        if (
            isinstance(self.schema_version, bool)
            or self.schema_version != PROXY_LEDGER_SCHEMA_VERSION
        ):
            raise ValueError(
                f"unsupported proxy ledger schema version {self.schema_version}; "
                f"expected {PROXY_LEDGER_SCHEMA_VERSION}"
            )
        for name in ("captured_at", "request_id", "preset_name", "requested_model"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"proxy ledger {name} must be a non-empty string")
        if not _is_digest(self.request_hash):
            raise ValueError("proxy ledger request_hash must be a lowercase SHA-256 digest")
        if not isinstance(self.pricing_snapshot, Mapping):
            raise ValueError("proxy ledger pricing_snapshot must be a mapping")
        pricing = pricing_from_snapshot(self.pricing_snapshot)
        if isinstance(self.pricing_version, bool) or not isinstance(self.pricing_version, int):
            raise ValueError("proxy ledger pricing_version must be an integer")
        if pricing.version != self.pricing_version:
            raise ValueError("proxy ledger pricing_version does not match pricing_snapshot")
        if not _is_digest(self.pricing_hash):
            raise ValueError("proxy ledger pricing_hash must be a lowercase SHA-256 digest")
        if self.pricing_hash != stable_hash(self.pricing_snapshot):
            raise ValueError("proxy ledger pricing_hash does not match pricing_snapshot")
        _validate_budget_gate(self.budget_gate)
        _validate_attempts(self.attempts)
        if self.selected_tier is not None and not isinstance(self.selected_tier, str):
            raise ValueError("proxy ledger selected_tier must be a string or null")
        if self.selected_model is not None and not isinstance(self.selected_model, str):
            raise ValueError("proxy ledger selected_model must be a string or null")
        if not isinstance(self.escalated, bool):
            raise ValueError("proxy ledger escalated must be a bool")
        if not _is_non_negative_number(self.total_cost_usd):
            raise ValueError("proxy ledger total_cost_usd must be a non-negative finite float")
        _validate_labels(self.labels)
        if self.previous_hash is not None and not _is_digest(self.previous_hash):
            raise ValueError("proxy ledger previous_hash must be null or a SHA-256 digest")
        if not _is_digest(self.record_hash):
            raise ValueError("proxy ledger record_hash must be a lowercase SHA-256 digest")
        if self.record_hash != _record_hash(self):
            raise ValueError("proxy ledger record_hash does not match its canonical payload")
        return self

    def with_previous_hash(self, previous_hash: str | None) -> ProxyLedgerRecord:
        """Return this record chained to ``previous_hash`` with a fresh digest."""

        unsealed = replace(self, previous_hash=previous_hash, record_hash="")
        return replace(unsealed, record_hash=_record_hash(unsealed)).validate()

    @classmethod
    def build(
        cls,
        *,
        captured_at: str,
        request_id: str,
        request_hash: str,
        preset_name: str,
        requested_model: str,
        budget_gate: Mapping[str, Any],
        attempts: Sequence[Mapping[str, Any]],
        selected_tier: str | None,
        selected_model: str | None,
        escalated: bool,
        pricing: PricingTable,
        labels: Mapping[str, Any],
    ) -> ProxyLedgerRecord:
        """Seal one proxy request into an unchained record (``previous_hash=None``)."""

        attempts_copy: list[dict[str, Any]] = []
        total_cost = 0.0
        models: set[str] = set()
        for index, attempt in enumerate(attempts):
            if not isinstance(attempt, Mapping):
                raise ValueError(f"proxy ledger attempts[{index}] must be a mapping")
            copied = _clone_json(dict(attempt))
            if "cost_usd" not in copied or not _is_non_negative_number(copied["cost_usd"]):
                raise ValueError(
                    f"proxy ledger attempts[{index}].cost_usd must be a non-negative finite number"
                )
            total_cost += float(copied["cost_usd"])
            model = copied.get("model")
            if isinstance(model, str) and model:
                models.add(model)
            attempts_copy.append(copied)

        if selected_model:
            models.add(str(selected_model))

        snapshot = pricing_snapshot(pricing, sorted(models))
        record = cls(
            schema_version=PROXY_LEDGER_SCHEMA_VERSION,
            captured_at=captured_at,
            request_id=request_id,
            request_hash=request_hash,
            preset_name=preset_name,
            requested_model=requested_model,
            budget_gate=_clone_json(dict(budget_gate)),
            attempts=attempts_copy,
            selected_tier=selected_tier,
            selected_model=selected_model,
            escalated=escalated,
            total_cost_usd=round(total_cost, 6),
            pricing_version=pricing.version,
            pricing_hash=stable_hash(snapshot),
            pricing_snapshot=snapshot,
            labels=_clone_json(dict(labels)),
            previous_hash=None,
            record_hash="",
        )
        return record.with_previous_hash(None)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ProxyLedgerRecord:
        if not isinstance(data, Mapping):
            raise ValueError("proxy ledger record must be a JSON object")
        allowed = {field.name for field in fields(cls)}
        unknown = sorted(set(data) - allowed)
        if unknown:
            raise ValueError(f"unknown proxy ledger fields: {', '.join(unknown)}")
        try:
            schema_version = _require_int(data["schema_version"], "schema_version")
            captured_at = _require_str(data["captured_at"], "captured_at")
            request_id = _require_str(data["request_id"], "request_id")
            request_hash = _require_str(data["request_hash"], "request_hash")
            preset_name = _require_str(data["preset_name"], "preset_name")
            requested_model = _require_str(data["requested_model"], "requested_model")
            budget_gate = _require_mapping_copy(data["budget_gate"], "budget_gate")
            raw_attempts = data["attempts"]
            if not isinstance(raw_attempts, list):
                raise ValueError("attempts must be a list")
            attempts = [
                _require_mapping_copy(item, f"attempts[{index}]")
                for index, item in enumerate(raw_attempts)
            ]
            selected_tier = _require_optional_str(data["selected_tier"], "selected_tier")
            selected_model = _require_optional_str(data["selected_model"], "selected_model")
            escalated = data["escalated"]
            if not isinstance(escalated, bool):
                raise ValueError("escalated must be a bool")
            raw_total = data["total_cost_usd"]
            if isinstance(raw_total, bool) or not isinstance(raw_total, int | float):
                raise ValueError("total_cost_usd must be numeric")
            total_cost_usd = float(raw_total)
            pricing_version = _require_int(data["pricing_version"], "pricing_version")
            pricing_hash = _require_str(data["pricing_hash"], "pricing_hash")
            pricing_snap = _require_mapping_copy(data["pricing_snapshot"], "pricing_snapshot")
            labels = _require_mapping_copy(data["labels"], "labels")
            previous_hash = _require_optional_str(data["previous_hash"], "previous_hash")
            record_hash = _require_str(data["record_hash"], "record_hash")
            record = cls(
                schema_version=schema_version,
                captured_at=captured_at,
                request_id=request_id,
                request_hash=request_hash,
                preset_name=preset_name,
                requested_model=requested_model,
                budget_gate=budget_gate,
                attempts=attempts,
                selected_tier=selected_tier,
                selected_model=selected_model,
                escalated=escalated,
                total_cost_usd=total_cost_usd,
                pricing_version=pricing_version,
                pricing_hash=pricing_hash,
                pricing_snapshot=pricing_snap,
                labels=labels,
                previous_hash=previous_hash,
                record_hash=record_hash,
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"malformed proxy ledger record: {exc}") from exc
        return record.validate()


def _record_hash(record: ProxyLedgerRecord) -> str:
    payload = record.to_dict()
    payload.pop("record_hash", None)
    return stable_hash(payload)


def _validate_budget_gate(budget_gate: Any) -> None:
    if not isinstance(budget_gate, Mapping):
        raise ValueError("proxy ledger budget_gate must be a mapping")
    if "allowed" not in budget_gate or not isinstance(budget_gate["allowed"], bool):
        raise ValueError("proxy ledger budget_gate must contain bool 'allowed'")


def _validate_attempts(attempts: Any) -> None:
    if not isinstance(attempts, list):
        raise ValueError("proxy ledger attempts must be a list")
    for index, attempt in enumerate(attempts):
        if not isinstance(attempt, Mapping):
            raise ValueError(f"proxy ledger attempts[{index}] must be a dict")
        missing = sorted(_REQUIRED_ATTEMPT_KEYS - set(attempt))
        if missing:
            raise ValueError(
                f"proxy ledger attempts[{index}] missing required fields: {', '.join(missing)}"
            )
        for key in ("tier", "provider", "model", "status"):
            if not isinstance(attempt[key], str):
                raise ValueError(f"proxy ledger attempts[{index}].{key} must be a string")
        if not attempt["model"].strip():
            raise ValueError(f"proxy ledger attempts[{index}].model must be a non-empty string")
        if not isinstance(attempt["usage"], Mapping):
            raise ValueError(f"proxy ledger attempts[{index}].usage must be a mapping")
        if not _is_non_negative_number(attempt["cost_usd"]):
            raise ValueError(
                f"proxy ledger attempts[{index}].cost_usd must be a non-negative finite number"
            )


def _validate_labels(labels: Any) -> None:
    if not isinstance(labels, Mapping):
        raise ValueError("proxy ledger labels must be a mapping")
    if "measured" not in labels or not isinstance(labels["measured"], bool):
        raise ValueError("proxy ledger labels must contain bool 'measured'")
    if (
        "provenance" not in labels
        or not isinstance(labels["provenance"], str)
        or not labels["provenance"].strip()
    ):
        raise ValueError("proxy ledger labels must contain non-empty str 'provenance'")


def _require_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    return value


def _require_str(value: Any, name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    return value


def _require_optional_str(value: Any, name: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string or null")
    return value


def _require_mapping_copy(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{name} must be a mapping")
    return _clone_json(dict(value))


@dataclass(frozen=True)
class ProxyJsonlLedger:
    """Append-only, hash-chained JSONL store for proxy audit records."""

    path: Path

    def __init__(self, path: Path | str) -> None:
        object.__setattr__(self, "path", Path(path))

    def append(self, record: ProxyLedgerRecord) -> ProxyLedgerRecord:
        return self.append_many((record,))[0]

    def append_many(self, records: Iterable[ProxyLedgerRecord]) -> list[ProxyLedgerRecord]:
        validated = [record.validate() for record in records]
        if not validated:
            return []
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a+", encoding="utf-8") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                handle.seek(0)
                raw = handle.read()
                existing = _decode(raw, self.path)
                _verify_chain(existing, self.path)
                previous_hash = existing[-1].record_hash if existing else None
                chained: list[ProxyLedgerRecord] = []
                for record in validated:
                    sealed = record.with_previous_hash(previous_hash)
                    chained.append(sealed)
                    previous_hash = sealed.record_hash
                separator = "\n" if raw and not raw.endswith("\n") else ""
                encoded = separator + "".join(
                    f"{canonical_json(record.to_dict())}\n" for record in chained
                )
                handle.seek(0, os.SEEK_END)
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
                return chained
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def iter_records(self) -> Iterator[ProxyLedgerRecord]:
        return iter(self.read_all())

    def read_all(self) -> list[ProxyLedgerRecord]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_SH)
            try:
                records = _decode(handle.read(), self.path)
                _verify_chain(records, self.path)
                return records
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _decode(raw: str, path: Path) -> list[ProxyLedgerRecord]:
    records: list[ProxyLedgerRecord] = []
    for line_number, line in enumerate(raw.split("\n"), start=1):
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"invalid proxy ledger JSON at {path}:{line_number}: {exc.msg}"
            ) from exc
        try:
            records.append(ProxyLedgerRecord.from_dict(payload))
        except ValueError as exc:
            raise ValueError(
                f"invalid proxy ledger record at {path}:{line_number}: {exc}"
            ) from exc
    return records


def _verify_chain(records: list[ProxyLedgerRecord], path: Path) -> None:
    previous_hash = None
    for line_number, record in enumerate(records, start=1):
        if record.previous_hash != previous_hash:
            raise ValueError(
                f"invalid proxy ledger hash chain at {path}:{line_number}: "
                "previous_hash does not match the prior record"
            )
        previous_hash = record.record_hash


@dataclass(frozen=True)
class ProxyLedgerVerification:
    """Verification report for a sequence of proxy ledger records."""

    records: int
    chain_ok: bool
    cost_replay_ok: bool
    total_cost_usd: float
    budget_blocked: int
    escalated: int
    issues: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return self.records > 0 and self.chain_ok and self.cost_replay_ok and not self.issues

    def to_dict(self) -> dict[str, Any]:
        return {
            "records": self.records,
            "chain_ok": self.chain_ok,
            "cost_replay_ok": self.cost_replay_ok,
            "total_cost_usd": self.total_cost_usd,
            "budget_blocked": self.budget_blocked,
            "escalated": self.escalated,
            "issues": list(self.issues),
            "ok": self.ok,
        }


def verify_proxy_records(records: Sequence[ProxyLedgerRecord]) -> ProxyLedgerVerification:
    """Verify hash-chain integrity and deterministic cost replay for proxy records."""

    chain_ok = True
    cost_replay_ok = True
    total_cost = 0.0
    budget_blocked = 0
    escalated = 0
    issues: list[str] = []
    previous_hash: str | None = None

    for index, record in enumerate(records):
        try:
            record.validate()
        except ValueError as exc:
            chain_ok = False
            issues.append(f"record[{index}] ({record.request_id}): {exc}")

        if record.previous_hash != previous_hash:
            chain_ok = False
            issues.append(
                f"record[{index}] ({record.request_id}): "
                "previous_hash does not match the prior record"
            )
        previous_hash = record.record_hash

        if isinstance(record.budget_gate, Mapping) and record.budget_gate.get("allowed") is False:
            budget_blocked += 1
        if record.escalated:
            escalated += 1
        if _is_non_negative_number(record.total_cost_usd):
            total_cost += float(record.total_cost_usd)

        try:
            pricing = pricing_from_snapshot(record.pricing_snapshot)
        except ValueError as exc:
            cost_replay_ok = False
            issues.append(f"record[{index}] ({record.request_id}): {exc}")
            continue

        attempt_sum = 0.0
        for attempt_idx, attempt in enumerate(record.attempts):
            if not isinstance(attempt, Mapping):
                cost_replay_ok = False
                issues.append(f"record[{index}].attempts[{attempt_idx}] is not a mapping")
                continue
            usage = attempt.get("usage")
            if not isinstance(usage, Mapping):
                cost_replay_ok = False
                issues.append(
                    f"record[{index}].attempts[{attempt_idx}].usage must be a mapping"
                )
                continue
            model = attempt.get("model")
            if (
                not isinstance(model, str)
                or not model.strip()
                or not _is_non_negative_number(attempt.get("cost_usd"))
            ):
                cost_replay_ok = False
                issues.append(
                    f"record[{index}].attempts[{attempt_idx}] has invalid model or cost_usd"
                )
                continue
            recorded = float(attempt["cost_usd"])
            attempt_sum += recorded
            if model not in pricing.models:
                cost_replay_ok = False
                issues.append(
                    f"record {index} attempt {attempt_idx} model {model!r} "
                    "is missing from pricing_snapshot"
                )
                continue
            expected = pricing.cost_usd(model, usage)
            if abs(expected - recorded) > _COST_TOLERANCE:
                cost_replay_ok = False
                issues.append(
                    f"record[{index}].attempts[{attempt_idx}].cost_usd mismatch: "
                    f"recorded={recorded:.6f}, expected={expected:.6f}"
                )

        if _is_non_negative_number(record.total_cost_usd):
            recorded_total = float(record.total_cost_usd)
            if abs(recorded_total - attempt_sum) > _COST_TOLERANCE:
                cost_replay_ok = False
                issues.append(
                    f"record[{index}].total_cost_usd mismatch: "
                    f"recorded={recorded_total:.6f}, sum_attempts={attempt_sum:.6f}"
                )

    return ProxyLedgerVerification(
        records=len(records),
        chain_ok=chain_ok,
        cost_replay_ok=cost_replay_ok,
        total_cost_usd=round(total_cost, 6),
        budget_blocked=budget_blocked,
        escalated=escalated,
        issues=tuple(issues),
    )


def verify_proxy_ledger(path: Path | str) -> ProxyLedgerVerification:
    """Verify hash-chain integrity and cost replay for an on-disk proxy ledger."""

    ledger_path = Path(path)
    if not ledger_path.exists():
        raise FileNotFoundError(f"proxy ledger not found: {ledger_path}")
    try:
        records = ProxyJsonlLedger(ledger_path).read_all()
    except ValueError as exc:
        return ProxyLedgerVerification(
            records=0,
            chain_ok=False,
            cost_replay_ok=False,
            total_cost_usd=0.0,
            budget_blocked=0,
            escalated=0,
            issues=(str(exc),),
        )
    return verify_proxy_records(records)
