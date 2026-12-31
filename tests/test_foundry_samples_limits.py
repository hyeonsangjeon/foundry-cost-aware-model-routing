"""The retry, cache and budget samples follow the same rules as ``src/router``.

The retry test gets real SDK errors from samples/foundry/offline_server.py on this machine.
Nothing waits for a retry: both sides get a fake sleep.
"""

from __future__ import annotations

import sys
import time
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

openai = pytest.importorskip("openai")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "samples" / "foundry"))

import budget_limit  # noqa: E402
import foundry_client  # noqa: E402
import offline_server  # noqa: E402
import timeout_and_retry  # noqa: E402
from cache_tokens import cached_tokens  # noqa: E402
from calculate_cost import CARD  # noqa: E402
from openai.types import CompletionUsage  # noqa: E402

from router.cockpit import CockpitController  # noqa: E402
from router.foundry_live import (  # noqa: E402
    AzureModelRouterClient,
    FoundryConfig,
    _usage_from_response,
)
from router.measure import (  # noqa: E402
    AzureMeasureClient,
    MeasureCandidate,
    RetryPolicy,
    run_candidate,
)
from router.pricing_engine import V2PricingEngine  # noqa: E402
from router.rate_card import RateCardV2, conservative_input_token_ceiling  # noqa: E402
from router.spend_gate import SpendLedger  # noqa: E402


@pytest.fixture(scope="module")
def card() -> RateCardV2:
    return RateCardV2.from_yaml(CARD)


@pytest.mark.parametrize("failure", [429, 500, 503, 400, 408, "read timeout"])
def test_retries_and_waits_match_the_measured_runs(monkeypatch, card, failure) -> None:
    def always_fail(deployment: str, body: dict) -> tuple[int, dict]:
        if failure == "read timeout":
            time.sleep(0.2)
            return 200, {}
        return failure, {"error": {"code": str(failure), "message": "refused"}}

    sent: list[tuple] = []

    def ask(*args):
        sent.append(args)
        return foundry_client.ask(*args)

    monkeypatch.setattr(offline_server, "answer", always_fail)
    monkeypatch.setattr(timeout_and_retry, "ask", ask)
    client = foundry_client.connect(read_timeout=0.05 if failure == "read timeout" else 10)
    messages = [{"role": "user", "content": "hello"}]

    waits: list[float] = []
    with pytest.raises(openai.APIError) as raised:
        timeout_and_retry.ask_with_retry(
            client, "any-model", messages, max_retries=7, sleep=waits.append
        )

    expected_waits: list[float] = []
    config = FoundryConfig(endpoint="https://unused/", deployment="any-model")
    rows, _ = run_candidate(
        AzureMeasureClient(AzureModelRouterClient(config=config, sdk_client=client)),
        {"task_id": "hello", "messages": messages},
        MeasureCandidate.coerce("any-model"),
        run_id="run", exp_id="exp", repeat_idx=1, pricing=V2PricingEngine(card),
        retry=RetryPolicy(max_retries=7), sleeper=expected_waits.append,
    )
    assert waits == expected_waits
    assert len(sent) == len(rows)
    if failure == "read timeout":
        assert isinstance(raised.value, openai.APITimeoutError)
        assert rows[-1]["http_status"] == 408
    else:
        assert raised.value.status_code == rows[-1]["http_status"] == failure


@pytest.mark.parametrize(("asked", "expected"), [("1500", [1.5, 1.5, 2, 4]), ("150000", [])])
def test_retry_waits_as_long_as_azure_asks_within_reason(monkeypatch, asked, expected) -> None:
    class Busy(offline_server._Handler):
        def end_headers(self) -> None:
            self.send_header("retry-after-ms", asked)
            super().end_headers()

    monkeypatch.setattr(offline_server, "_Handler", Busy)
    monkeypatch.setattr(offline_server, "answer", lambda *args: (429, {"error": {}}))
    messages = [{"role": "user", "content": "hello"}]
    waits: list[float] = []
    with pytest.raises(openai.RateLimitError):
        timeout_and_retry.ask_with_retry(
            foundry_client.connect(), "any-model", messages, sleep=waits.append
        )
    assert waits == expected


@pytest.mark.parametrize(("details", "expected"), [
    ({}, None),
    ({"prompt_tokens_details": {}}, None),
    ({"prompt_tokens_details": {"cached_tokens": 0}}, 0),
    ({"prompt_tokens_details": {"cached_tokens": 149}}, 149),
])
def test_missing_cached_count_is_not_a_zero(details: dict, expected: int | None) -> None:
    usage = CompletionUsage(prompt_tokens=155, completion_tokens=1, total_tokens=156, **details)
    reply = foundry_client.Reply("d", "m", "", "stop", usage, 0.0)
    assert cached_tokens(reply) == expected
    # What the experiments saved, and why their logs can't tell the first three apart.
    assert _usage_from_response(SimpleNamespace(usage=usage))["cached"] == (expected or 0)


def test_reservation_matches_the_browser_run_screen(card: RateCardV2) -> None:
    messages = foundry_client.load_task("span-gaps")
    tokens = {"input": conservative_input_token_ceiling(messages), "output": 8192}
    router = MeasureCandidate("model-router", "model-router", router=True)
    expected = CockpitController._v2_cell_ceiling(V2PricingEngine(card), router, tokens)
    assert budget_limit.most_it_could_cost(messages, 8192, card) == expected


def test_budget_loop_never_commits_more_than_the_budget(monkeypatch, card) -> None:
    """Three requests that each use up their reservation, then one that doesn't fit."""
    tasks = budget_limit.TASK_IDS[:4]
    prompts = [foundry_client.load_task(task) for task in tasks]
    most = [budget_limit.most_it_could_cost(prompt, 8192, card) for prompt in prompts]
    ledger = SpendLedger.create("1.50")
    assert sum(most[:3]) <= ledger.budget_usd < sum(most)

    sent: list[list] = []
    committed: list[Decimal] = []

    def ask_with_retry(client: object, router: str, messages: list, max_tokens: int):
        sent.append(messages)
        committed.append(ledger.authorized_upper_bound)
        if len(sent) == 2:
            raise openai.APITimeoutError(request=SimpleNamespace(headers={}))
        tokens = conservative_input_token_ceiling(messages)
        usage = CompletionUsage(
            prompt_tokens=tokens, completion_tokens=max_tokens, total_tokens=tokens + max_tokens
        )
        model = "gpt-5.6-sol" if len(sent) == 1 else "not-on-the-card"
        return foundry_client.Reply(router, model, "", "length", usage, 0.0)

    monkeypatch.setattr(budget_limit, "ask_with_retry", ask_with_retry)
    budget_limit.run_within_budget(None, "model-router", tasks, card, ledger)

    assert sent == prompts[:3]
    assert committed == [most[0], sum(most[:2]), sum(most[:3])]
    # The timeout and the reply without a rate keep their reservations.
    assert ledger.known_derived_total == most[0]
    assert ledger.unreconciled_exposure == most[1] + most[2]
