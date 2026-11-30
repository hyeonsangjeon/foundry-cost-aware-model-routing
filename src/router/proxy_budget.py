"""Thread-safe reservation budget gate and conservative cost estimator for the proxy."""

from __future__ import annotations

import itertools
import math
import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .pricing import TokenRates

_EPSILON = 1e-9
_DEFAULT_MAX_OUTPUT_TOKENS = 1024

__all__ = [
    "BudgetExceededError",
    "BudgetReservation",
    "BudgetSnapshot",
    "ProxyBudgetGate",
    "estimate_max_cost_usd",
]


class BudgetExceededError(RuntimeError):
    """Raised when a proxy request would exceed configured budget caps."""

    def __init__(
        self,
        requested_usd: float,
        remaining_usd: float,
        cap_usd: float,
        reason: str,
        message: str | None = None,
    ) -> None:
        self.requested_usd = float(requested_usd)
        self.remaining_usd = float(remaining_usd)
        self.cap_usd = float(cap_usd)
        self.reason = str(reason)
        detail = message or (
            f"proxy budget exceeded ({self.reason}): requested ${self.requested_usd:.6f}, "
            f"remaining ${self.remaining_usd:.6f}, cap ${self.cap_usd:.6f}"
        )
        super().__init__(detail)


@dataclass(frozen=True)
class BudgetReservation:
    """An admitted pre-dispatch budget reservation."""

    reservation_id: str
    reserved_usd: float
    spent_before_usd: float
    cap_usd: float | None
    remaining_after_reserve_usd: float | None


@dataclass(frozen=True)
class BudgetSnapshot:
    """Point-in-time accounting snapshot for :class:`ProxyBudgetGate`."""

    cap_usd: float | None
    max_request_usd: float | None
    spent_usd: float
    reserved_usd: float
    remaining_usd: float | None
    blocked_requests: int
    settled_requests: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "cap_usd": self.cap_usd,
            "max_request_usd": self.max_request_usd,
            "spent_usd": self.spent_usd,
            "reserved_usd": self.reserved_usd,
            "remaining_usd": self.remaining_usd,
            "blocked_requests": self.blocked_requests,
            "settled_requests": self.settled_requests,
        }


class ProxyBudgetGate:
    """Thread-safe reserve/settle/release budget gate for live proxy traffic."""

    def __init__(
        self,
        *,
        max_budget_usd: float | None = None,
        max_request_usd: float | None = None,
    ) -> None:
        self._max_budget_usd = (
            None
            if max_budget_usd is None
            else _validate_non_negative_float(max_budget_usd, "max_budget_usd")
        )
        self._max_request_usd = (
            None
            if max_request_usd is None
            else _validate_non_negative_float(max_request_usd, "max_request_usd")
        )
        self._lock = threading.Lock()
        self._spent_usd = 0.0
        self._open: dict[str, float] = {}
        self._blocked_requests = 0
        self._settled_requests = 0
        self._seq = itertools.count(1)

    @property
    def max_budget_usd(self) -> float | None:
        return self._max_budget_usd

    @property
    def max_request_usd(self) -> float | None:
        return self._max_request_usd

    def reserve(
        self,
        estimated_usd: float,
        *,
        already_spent_in_request_usd: float = 0.0,
    ) -> BudgetReservation:
        """Reserve estimated worst-case spend before upstream dispatch."""

        estimated = _validate_non_negative_float(estimated_usd, "estimated_usd")
        if estimated == 0.0:
            estimated = 0.0
        already_spent = _validate_non_negative_float(
            already_spent_in_request_usd, "already_spent_in_request_usd"
        )
        with self._lock:
            spent_before = self._spent_usd
            reserved_before = sum(self._open.values())

            if estimated > 0.0:
                request_total = round(already_spent + estimated, 9)
                if (
                    self._max_request_usd is not None
                    and already_spent + estimated > self._max_request_usd + _EPSILON
                ):
                    self._blocked_requests += 1
                    remaining = (
                        max(0.0, round(self._max_budget_usd - spent_before - reserved_before, 9))
                        if self._max_budget_usd is not None
                        else self._max_request_usd
                    )
                    raise BudgetExceededError(
                        requested_usd=request_total,
                        remaining_usd=remaining,
                        cap_usd=self._max_request_usd,
                        reason="max_request_usd_exceeded",
                    )

                if (
                    self._max_budget_usd is not None
                    and spent_before + reserved_before + estimated > self._max_budget_usd + _EPSILON
                ):
                    self._blocked_requests += 1
                    remaining = max(
                        0.0, round(self._max_budget_usd - spent_before - reserved_before, 9)
                    )
                    raise BudgetExceededError(
                        requested_usd=estimated,
                        remaining_usd=remaining,
                        cap_usd=self._max_budget_usd,
                        reason="max_budget_usd_exceeded",
                    )

            reservation_id = f"res-{next(self._seq):06d}"
            self._open[reservation_id] = estimated
            remaining_after = (
                max(
                    0.0,
                    round(self._max_budget_usd - spent_before - reserved_before - estimated, 9),
                )
                if self._max_budget_usd is not None
                else None
            )
            return BudgetReservation(
                reservation_id=reservation_id,
                reserved_usd=estimated,
                spent_before_usd=round(spent_before, 9),
                cap_usd=self._max_budget_usd,
                remaining_after_reserve_usd=remaining_after,
            )

    def settle(self, reservation: BudgetReservation, actual_usd: float) -> BudgetSnapshot:
        """Settle a reservation with actual billed cost (idempotent per reservation_id)."""

        actual = _validate_finite_float(actual_usd, "actual_usd")
        with self._lock:
            if reservation.reservation_id in self._open:
                self._open.pop(reservation.reservation_id)
                self._spent_usd += max(0.0, actual)
                self._settled_requests += 1
            return self._snapshot_locked()

    def release(self, reservation: BudgetReservation) -> BudgetSnapshot:
        """Release an unused reservation without adding spend (idempotent per reservation_id)."""

        with self._lock:
            self._open.pop(reservation.reservation_id, None)
            return self._snapshot_locked()

    def snapshot(self) -> BudgetSnapshot:
        """Return a thread-safe snapshot of current budget accounting."""

        with self._lock:
            return self._snapshot_locked()

    def _snapshot_locked(self) -> BudgetSnapshot:
        spent = round(self._spent_usd, 9)
        reserved = round(sum(self._open.values()), 9)
        remaining = (
            max(0.0, round(self._max_budget_usd - spent - reserved, 9))
            if self._max_budget_usd is not None
            else None
        )
        return BudgetSnapshot(
            cap_usd=self._max_budget_usd,
            max_request_usd=self._max_request_usd,
            spent_usd=spent,
            reserved_usd=reserved,
            remaining_usd=remaining,
            blocked_requests=self._blocked_requests,
            settled_requests=self._settled_requests,
        )


def estimate_max_cost_usd(
    messages: Sequence[Mapping[str, Any]],
    max_tokens: int | None,
    rates: TokenRates,
) -> float:
    """Deterministic conservative worst-case USD cost estimate for a chat request."""

    total_chars = sum(
        _content_chars(message.get("content"))
        for message in messages
        if isinstance(message, Mapping)
    )
    input_tokens = max(1, math.ceil(total_chars / 3))
    output_tokens = (
        int(max_tokens)
        if (max_tokens is not None and not isinstance(max_tokens, bool) and max_tokens > 0)
        else _DEFAULT_MAX_OUTPUT_TOKENS
    )
    return round((input_tokens * rates.input + output_tokens * rates.output) / 1_000_000, 6)


def _content_chars(content: Any) -> int:
    if content is None:
        return 0
    if isinstance(content, str):
        return len(content)
    if isinstance(content, Sequence) and not isinstance(content, bytes | bytearray):
        total = 0
        for part in content:
            if isinstance(part, str):
                total += len(part)
            elif isinstance(part, Mapping):
                text = part.get("text")
                if isinstance(text, str):
                    total += len(text)
                elif isinstance(part.get("content"), str):
                    total += len(part["content"])
                else:
                    total += len(str(part))
            elif part is not None:
                total += len(str(part))
        return total
    return len(str(content))


def _validate_finite_float(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"{name} must be a finite number")
    amount = float(value)
    if not math.isfinite(amount):
        raise ValueError(f"{name} must be finite, got {value!r}")
    return amount


def _validate_non_negative_float(value: Any, name: str) -> float:
    amount = _validate_finite_float(value, name)
    if amount < 0.0:
        raise ValueError(f"{name} must be non-negative, got {value!r}")
    return amount
