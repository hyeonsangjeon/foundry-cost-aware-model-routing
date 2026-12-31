"""Live Azure AI Foundry Model Router bridge — *measured* spend, opt-in and gated.

Everything else in this repo is an offline projection over synthetic telemetry
(``measured = false``). This module is the single, isolated seam where a real
Azure AI Foundry **Model Router** deployment turns those projections into
**measured** numbers: it sends real prompts, reads the router's real per-prompt
model choice *and* the real token ``usage`` it billed, and prices that actual
usage. That is the only thing here that egresses, and it only does so when you
explicitly opt in with credentials.

Honesty boundary (kept deliberately strict):

* **Spend can be measured; quality cannot — not by this repo.** A live call
  returns real tokens, so ``total_cost_usd`` is genuine measured spend. Whether
  each answer was *good* still needs a grader you supply; without one, coverage
  falls back to the offline signal projection and is labelled
  ``coverage_measured = false``.
* **``measured = true`` is reserved for a fresh live call.** Replaying a recorded
  usage snapshot exercises the exact same scoring path but is labelled
  ``provenance = recorded`` and ``measured = false`` — a captured measurement,
  not a new one.
* **The default path never egresses.** The Azure SDK is an optional dependency,
  imported lazily only when you build :class:`AzureModelRouterClient`; the client
  is otherwise an injected seam (like :class:`router.metrics.FoundryMetricsEmitter`),
  so tests and CI stay pure-stdlib and deterministic.

The bundled workload is synthetic telemetry with **no prompt text**, so it cannot
be sent to a live endpoint. A real measured run needs a workload whose tasks
carry a ``prompt`` (or ``messages``). CI proves the scoring path with a recorded
usage fixture instead — see :func:`load_recorded_usage`.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Mapping, MutableMapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol, runtime_checkable
from urllib.parse import urlsplit

from policy import PolicyTable

from .annotations import router_cost_disclosure
from .pricing import PricingTable, answer_tokens
from .select import is_clean

# Default Azure OpenAI data-plane API version used when the environment does not
# pin one. Model Router is reached through the standard chat-completions surface.
DEFAULT_API_VERSION = "2024-10-21"

# Default AAD scope for data-plane calls to Azure AI / Cognitive Services.
DEFAULT_TOKEN_SCOPE = "https://cognitiveservices.azure.com/.default"

# Environment variables read for the live bridge. The first present value in each
# tuple wins, so both the Foundry-specific and the generic Azure OpenAI names work.
FOUNDRY_LIVE_ENV_VARS: dict[str, tuple[str, ...]] = {
    "endpoint": ("AZURE_AI_FOUNDRY_ENDPOINT", "AZURE_OPENAI_ENDPOINT"),
    "inference_endpoint": (
        "AZURE_AI_FOUNDRY_INFERENCE_ENDPOINT",
        "AZURE_AI_INFERENCE_ENDPOINT",
    ),
    "deployment": ("AZURE_AI_FOUNDRY_MODEL_ROUTER", "AZURE_MODEL_ROUTER_DEPLOYMENT"),
    "api_key": ("AZURE_AI_FOUNDRY_API_KEY", "AZURE_OPENAI_API_KEY"),
    "api_version": ("AZURE_AI_FOUNDRY_API_VERSION", "AZURE_OPENAI_API_VERSION"),
    "auth_mode": ("AZURE_AI_FOUNDRY_AUTH",),
    "token_scope": ("AZURE_AI_FOUNDRY_TOKEN_SCOPE",),
    "connection_string": (
        "AZURE_AI_FOUNDRY_CONNECTION_STRING",
        "APPLICATIONINSIGHTS_CONNECTION_STRING",
    ),
    "pricing_path": ("FOUNDRY_PRICING_PATH", "COST_ROUTER_PRICING"),
}

# Accepted spellings of AZURE_AI_FOUNDRY_AUTH that select Microsoft Entra ID
# (Azure AD) token auth instead of an API key.
ENTRA_AUTH_ALIASES: frozenset[str] = frozenset(
    {"entra", "entra-id", "entraid", "aad", "azuread", "azure_ad", "azure-ad", "identity"}
)
KEY_AUTH_ALIASES: frozenset[str] = frozenset({"key", "apikey", "api_key", "api-key"})

# Provider labels that select the Azure AI Model Inference surface instead of the
# Azure OpenAI chat-completions route. Kept in sync with fleet.normalize_provider
# but defined locally to avoid a fleet -> foundry_arena -> foundry_live import cycle.
FOUNDRY_PROVIDER_ALIASES: frozenset[str] = frozenset(
    {"foundry", "inference", "ai-inference", "model-inference", "maas"}
)

# --------------------------------------------------------------------------- #
# azure-ai-inference scope-out (BOLT-03B decision)
# --------------------------------------------------------------------------- #
#
# The golden path (Model Router + direct gpt-5.x arms) speaks the Azure OpenAI
# ``chat/completions`` surface through the ``openai`` SDK. The partner surface
# (``provider=foundry``) is served by ``azure-ai-inference``, a beta SDK that
# Microsoft has documented for retirement. We deliberately do NOT migrate it in
# 03B: it is opt-in, it is not on any benchmark arm, and migrating would widen
# scope without changing a single measured number. Instead we *scope it out* and
# enforce that scope-out in code — a partner arm may never enter benchmark or a
# publishable path on a retiring SDK, and that must fail loudly, not silently.
AZURE_AI_INFERENCE_RETIREMENT_DATE: str = "2026-08-26"
AZURE_AI_INFERENCE_SCOPE_OUT_REASON: str = (
    "azure-ai-inference (provider=foundry) is a beta SDK documented for "
    f"retirement on {AZURE_AI_INFERENCE_RETIREMENT_DATE}; it is scoped out of "
    "benchmark/publishable measurement in BOLT-03B and must be migrated to an "
    "OpenAI v1 surface before it can carry a measured cost claim."
)


class ProviderScopedOutError(RuntimeError):
    """Raised when a scoped-out provider is used on a benchmark/publishable path."""


def is_benchmark_run_mode(run_mode: str | None) -> bool:
    """Whether a plan's ``run_mode`` puts its calls on the measured benchmark path.

    One predicate with one spelling, because more than one place has to make this
    decision: the scope-out gate below, and every site that builds a live client
    from a resolved plan and has to tell that client which path it is on. Those
    sites are wired in separately (``cli._live_measure_client`` and the cockpit's
    ``_live_client_factory``; the plan-less routes refuse rather than dispatch), and
    the failure this guards against is precisely that one of them decides
    differently. A bare ``== "benchmark"`` in each caller is how ``run_mode``
    ends up meaning one thing in the accounting layer and another at the socket.

    ``run_mode`` is validated against :data:`router.run_plan.RUN_MODES` when the
    plan resolves, so anything unrecognised has already been rejected upstream;
    the normalising here is for callers that read the raw ``execution`` mapping,
    where the value can still be ``None``.
    """

    return str(run_mode or "").strip().lower() == "benchmark"


def assert_provider_benchmark_safe(
    provider: str | None, *, run_mode: str | None = None, publishable: bool = False
) -> None:
    """Fail closed when a scoped-out provider enters a benchmark/publishable path.

    ``provider=foundry`` (the retiring ``azure-ai-inference`` surface) may be used
    for an opt-in wiring smoke, but it must never silently carry a measured
    benchmark cost or a publishable result. A documentation note alone is not
    enough — if someone later points a benchmark at that arm, the run must abort
    on the retiring SDK rather than pass quietly.
    """

    label = str(provider or "").strip().lower()
    if label not in FOUNDRY_PROVIDER_ALIASES:
        return
    if publishable or is_benchmark_run_mode(run_mode):
        raise ProviderScopedOutError(AZURE_AI_INFERENCE_SCOPE_OUT_REASON)


#: The transport cutoffs this repository *commits to*, in seconds — what a fresh
#: clone gets when the run config pins nothing. Keyed by the resolved-plan
#: ``execution["retry"]`` field names, because that mapping is the wire format
#: between the plan resolver and the live client, so both read these values from
#: here and cannot drift apart. ``foundry.example.yaml`` is pinned to the same
#: numbers by a test.
#:
#: These are ``int`` on purpose. They land verbatim in ``execution["retry"]``,
#: which is canonically JSON-serialised into ``plan_hash``; ``90`` and ``90.0``
#: are different bytes there, so widening them to float would silently move the
#: hash of every config that does not pin its own timeouts.
COMMITTED_TRANSPORT_DEFAULTS: Mapping[str, int] = {
    "connect_timeout_seconds": 10,
    "read_timeout_seconds": 90,
    "write_timeout_seconds": 30,
    "pool_timeout_seconds": 10,
    "overall_timeout_seconds": 120,
}


@dataclass(frozen=True)
class TransportTimeouts:
    """Resolved per-transport HTTP cutoffs plus the runner's overall deadline.

    The four transport cutoffs are wired straight into the live HTTP client so a
    stalled connect/read/write/pool phase is bounded at the socket. ``overall``
    is *not* wired anywhere: :meth:`to_httpx` builds a timeout from
    connect/read/write/pool only, and no runner-side deadline bounds a whole
    attempt, so ``overall`` currently acts as a validation ceiling (each
    transport cutoff must fit inside it) rather than an enforced budget. Values
    are seconds; the defaults come from :data:`COMMITTED_TRANSPORT_DEFAULTS`.
    """

    connect: float = float(COMMITTED_TRANSPORT_DEFAULTS["connect_timeout_seconds"])
    read: float = float(COMMITTED_TRANSPORT_DEFAULTS["read_timeout_seconds"])
    write: float = float(COMMITTED_TRANSPORT_DEFAULTS["write_timeout_seconds"])
    pool: float = float(COMMITTED_TRANSPORT_DEFAULTS["pool_timeout_seconds"])
    overall: float = float(COMMITTED_TRANSPORT_DEFAULTS["overall_timeout_seconds"])

    def __post_init__(self) -> None:
        for name in ("connect", "read", "write", "pool", "overall"):
            value = getattr(self, name)
            if not isinstance(value, int | float) or isinstance(value, bool):
                raise ValueError(f"timeout {name!r} must be a number, got {value!r}")
            if value <= 0 or value != value or value in (float("inf"), float("-inf")):
                raise ValueError(f"timeout {name!r} must be finite and positive")
        for name in ("connect", "read", "write", "pool"):
            if getattr(self, name) > self.overall:
                raise ValueError(
                    f"transport cutoff {name!r}={getattr(self, name)} exceeds the "
                    f"overall deadline {self.overall}"
                )

    @classmethod
    def from_retry(cls, retry: Mapping[str, Any] | None) -> TransportTimeouts:
        """Build from a resolved-plan ``retry`` mapping (missing keys -> defaults)."""

        data = dict(retry or {})
        defaults = COMMITTED_TRANSPORT_DEFAULTS
        return cls(
            connect=float(data.get("connect_timeout_seconds", defaults["connect_timeout_seconds"])),
            read=float(data.get("read_timeout_seconds", defaults["read_timeout_seconds"])),
            write=float(data.get("write_timeout_seconds", defaults["write_timeout_seconds"])),
            pool=float(data.get("pool_timeout_seconds", defaults["pool_timeout_seconds"])),
            overall=float(data.get("overall_timeout_seconds", defaults["overall_timeout_seconds"])),
        )

    def to_httpx(self) -> Any:
        """Build the SDK's timeout object (lazy import; only on the live SDK path).

        ``openai.Timeout`` is ``httpx.Timeout`` on SDK 1.x and 2.x and
        ``httpx2.Timeout`` on 3.x, which no longer installs ``httpx``. Importing
        it from the SDK keeps the read cutoff in force on every version.

        ``overall`` is deliberately absent: the SDK has no whole-attempt budget in
        this shape, and nothing else imposes one, so an approval surface that
        prints ``overall`` must label it as not enforced.
        """

        from openai import Timeout

        return Timeout(
            connect=self.connect, read=self.read, write=self.write, pool=self.pool
        )


# Task fields tried, in order, to find the prompt text to send to a live router.
PROMPT_FIELDS: tuple[str, ...] = ("prompt", "text", "input", "question")


def load_dotenv_file(
    path: Path | str = ".env",
    *,
    environ: MutableMapping[str, str] | None = None,
    override: bool = False,
) -> list[str]:
    """Populate ``environ`` from a ``.env`` file; return the names actually set.

    The live bridge and metrics emitter read :data:`os.environ`, and the manual
    tells users to put their Foundry settings in ``.env`` — this is the small,
    dependency-free loader that makes that promise real. It is deliberately
    conservative so the offline/deterministic default is never disturbed:

    * A missing file is a no-op (returns ``[]``); CI and default runs carry no
      ``.env`` and are unaffected.
    * With ``override=False`` (the default) an existing, non-empty environment
      value **wins**, so explicit exports and CI settings are never replaced.
    * Only ``KEY=VALUE`` lines are honoured. Blank lines, ``#`` comments and a
      leading ``export`` are ignored; surrounding single/double quotes are
      stripped. There is no shell expansion and no command execution — values
      are taken literally.

    Never prints or logs values; secrets live only in ``environ``.
    """

    target = os.environ if environ is None else environ
    env_path = Path(path)
    if not env_path.is_file():
        return []
    applied: list[str] = []
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].lstrip()
        key, sep, value = line.partition("=")
        key = key.strip()
        if not sep or not key.isidentifier():
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if not override and target.get(key):
            continue
        target[key] = value
        applied.append(key)
    return applied


@dataclass(frozen=True)
class FoundryConfig:
    """Aggregated, redaction-aware view of the Azure AI Foundry configuration.

    Collects every environment variable the live bridge and the metrics emitter
    read, and exposes a :meth:`status` summary that is safe to print — secrets
    are never returned in the clear. Holds no SDK objects and performs no I/O.
    """

    endpoint: str | None = None
    inference_endpoint: str | None = None
    deployment: str | None = None
    api_key: str | None = None
    api_version: str | None = None
    auth_mode: str | None = None
    token_scope: str | None = None
    connection_string: str | None = None
    pricing_path: str | None = None

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> FoundryConfig:
        """Build a config snapshot from environment variables (no I/O, no egress)."""

        environ = env if env is not None else os.environ
        return cls(
            endpoint=_first_env(environ, FOUNDRY_LIVE_ENV_VARS["endpoint"]),
            inference_endpoint=_first_env(environ, FOUNDRY_LIVE_ENV_VARS["inference_endpoint"]),
            deployment=_first_env(environ, FOUNDRY_LIVE_ENV_VARS["deployment"]),
            api_key=_first_env(environ, FOUNDRY_LIVE_ENV_VARS["api_key"]),
            api_version=_first_env(environ, FOUNDRY_LIVE_ENV_VARS["api_version"]),
            auth_mode=_first_env(environ, FOUNDRY_LIVE_ENV_VARS["auth_mode"]),
            token_scope=_first_env(environ, FOUNDRY_LIVE_ENV_VARS["token_scope"]),
            connection_string=_first_env(environ, FOUNDRY_LIVE_ENV_VARS["connection_string"]),
            pricing_path=_first_env(environ, FOUNDRY_LIVE_ENV_VARS["pricing_path"]),
        )

    @property
    def resolved_api_version(self) -> str:
        return self.api_version or DEFAULT_API_VERSION

    @property
    def resolved_token_scope(self) -> str:
        """AAD scope requested for Entra ID tokens (data-plane default)."""

        return self.token_scope or DEFAULT_TOKEN_SCOPE

    @property
    def resolved_inference_endpoint(self) -> str | None:
        """Base URL for the Azure AI **Model Inference** surface (partner models).

        Partner/OSS deployments (DeepSeek, Mistral, Cohere, Llama, Phi, xAI,
        Moonshot) on a Foundry (``kind=AIServices``) resource are reached at
        ``https://<resource>.services.ai.azure.com/models`` rather than the Azure
        OpenAI ``chat/completions`` route. An explicit
        ``AZURE_AI_FOUNDRY_INFERENCE_ENDPOINT`` wins; otherwise it is derived from
        the resource name in :attr:`endpoint`. Returns ``None`` when no endpoint
        is configured or the host is not a recognisable Azure resource host.
        """

        if self.inference_endpoint:
            return self.inference_endpoint.rstrip("/")
        if not self.endpoint:
            return None
        host = urlsplit(self.endpoint).hostname or ""
        name = host.split(".", 1)[0].strip()
        if not name or "." not in host:
            return None
        return f"https://{name}.services.ai.azure.com/models"

    @property
    def router_configured(self) -> bool:
        """True when an endpoint and a router deployment are both set."""

        return bool(self.endpoint and self.deployment)

    @property
    def auth_method(self) -> str:
        """How the live client will authenticate: ``"key"``, ``"entra"`` or ``"none"``.

        ``AZURE_AI_FOUNDRY_AUTH`` forces the choice when set (``entra``/``aad`` →
        Microsoft Entra ID, ``key`` → API key). Otherwise the method is inferred:
        an API key selects key auth; a configured router with **no** key falls back
        to Entra ID (a bearer token minted from your Azure identity at call time),
        which is the only path when the resource has local/key auth disabled.
        """

        mode = (self.auth_mode or "").strip().lower()
        if mode in ENTRA_AUTH_ALIASES:
            return "entra" if self.router_configured else "none"
        if mode in KEY_AUTH_ALIASES:
            return "key" if self.api_key else "none"
        if self.api_key:
            return "key"
        if self.router_configured:
            return "entra"
        return "none"

    @property
    def credentialed(self) -> bool:
        """True when the router is configured *and* an auth method is available.

        Key auth requires an API key; Microsoft Entra ID auth requires only a
        configured router — the bearer token is fetched from your Azure identity
        (``az login`` / managed identity) when the first live call is made.
        """

        if not self.router_configured:
            return False
        method = self.auth_method
        if method == "key":
            return bool(self.api_key)
        return method == "entra"

    @property
    def observability_configured(self) -> bool:
        """True when a Foundry / Application Insights connection string is set."""

        return bool(self.connection_string)

    def missing(self) -> list[str]:
        """Return the human-readable names of the still-missing required settings.

        Under Microsoft Entra ID auth the API key is **not** required, so it is
        omitted from the gap list once the router is configured for Entra.
        """

        gaps: list[str] = []
        if not self.endpoint:
            gaps.append(FOUNDRY_LIVE_ENV_VARS["endpoint"][0])
        if not self.deployment:
            gaps.append(FOUNDRY_LIVE_ENV_VARS["deployment"][0])
        if self.auth_method != "entra" and not self.api_key:
            gaps.append(FOUNDRY_LIVE_ENV_VARS["api_key"][0])
        return gaps

    def status(self) -> dict[str, Any]:
        """Return a **redacted** status dict safe to print or serve.

        Endpoints are host-only, keys and connection strings are masked to their
        last four characters, and deployment/API-version (not secrets) are shown
        verbatim so an operator can confirm what is wired without leaking secrets.
        """

        return {
            "router_configured": self.router_configured,
            "credentialed": self.credentialed,
            "auth_method": self.auth_method,
            "token_scope": self.resolved_token_scope if self.auth_method == "entra" else None,
            "observability_configured": self.observability_configured,
            "endpoint": _redact_endpoint(self.endpoint),
            "deployment": self.deployment or None,
            "api_key": _mask_secret(self.api_key),
            "api_version": self.resolved_api_version,
            "connection_string": _mask_secret(self.connection_string),
            "pricing_path": self.pricing_path or "(bundled illustrative — measured=false)",
            "missing": self.missing(),
            "measured": False,
        }


# A dated model id like ``gpt-5.4-2026-03-05`` normalizes to its base ``gpt-5.4``
# (vendor/tier kept, only the version date stripped) so it prices and displays
# against the stable row in a pricing table.
_VERSION_SUFFIX = re.compile(r"-\d{4}-\d{2}-\d{2}$")


def normalize_model_name(model: str | None) -> str:
    """Strip a trailing ``-YYYY-MM-DD`` version suffix from a model id."""

    if not model:
        return ""
    return _VERSION_SUFFIX.sub("", model.strip())


@dataclass(frozen=True)
class RouterOutcome:
    """One task's real router result: the chosen model and the tokens it billed.

    ``usage`` is normalized to the pricing table's token kinds
    (``input``/``cached``/``output``/``reasoning``). ``provenance`` records how
    the outcome was obtained: ``live`` (a fresh call — the only value that lets a
    summary claim ``measured = true``), ``recorded`` (replayed snapshot), or
    ``illustrative``.
    """

    model: str
    usage: dict[str, float]
    provenance: str = "live"
    content: str | None = None

    def cost_usd(
        self, pricing: PricingTable, *, model_aliases: Mapping[str, str] | None = None
    ) -> float:
        key = (model_aliases or {}).get(self.model, self.model)
        return pricing.cost_usd(key, self.usage)


@runtime_checkable
class MeasuringRouterClient(Protocol):
    """Anything that turns one task into a :class:`RouterOutcome`."""

    def complete(self, task: Mapping[str, Any]) -> RouterOutcome:  # pragma: no cover - protocol
        ...


@dataclass
class RecordedRouterClient:
    """Replay recorded per-task outcomes — no network, fully deterministic.

    Used by CI and demos to exercise the measured scoring path without a live
    call. Every outcome it returns carries ``provenance = recorded`` (unless the
    fixture said otherwise), so summaries built from it are honestly *not*
    ``measured = true``.
    """

    outcomes: Mapping[str, RouterOutcome]
    key_field: str = "task_id"

    def complete(self, task: Mapping[str, Any]) -> RouterOutcome:
        task_id = str(task.get(self.key_field, task.get("id", "")))
        outcome = self.outcomes.get(task_id)
        if outcome is None:
            raise KeyError(f"no recorded outcome for task {task_id!r}")
        return outcome


@dataclass
class AzureModelRouterClient:
    """Live client for an Azure AI Foundry Model Router deployment.

    Calls the deployment through the standard chat-completions surface, then
    reads the response's ``model`` (the underlying model the router picked) and
    its real ``usage`` (the tokens Azure billed). The Azure SDK is imported
    lazily in :meth:`_sdk_client`, so importing this module never requires it and
    the default path never egresses.

    Authentication follows ``config.auth_method``: an API key when one is set,
    otherwise a Microsoft Entra ID (Azure AD) bearer token — the keyless path for
    resources with local auth disabled. Inject ``sdk_client`` to test without a
    network or an SDK, or inject ``token_provider`` to exercise the Entra branch
    without ``azure-identity`` or a real identity.
    """

    config: FoundryConfig
    sdk_client: Any = None
    inference_client: Any = None
    token_provider: Callable[[], str] | None = None
    max_output_tokens: int = 512
    temperature: float | None = None
    timeouts: TransportTimeouts | None = None
    #: Whether this client is dispatching a measured benchmark. It selects which
    #: run_mode :func:`assert_provider_benchmark_safe` is evaluated against, so
    #: every builder that constructs this client from a resolved plan must set it
    #: from that plan's ``run_mode`` via :func:`is_benchmark_run_mode`. Left at
    #: the default, the scope-out gate below can only ever see a smoke.
    benchmark_mode: bool = False

    def complete(
        self,
        task: Mapping[str, Any],
        *,
        deployment: str | None = None,
        provider: str = "openai",
    ) -> RouterOutcome:
        """Run one task through a deployment and capture its real usage.

        ``deployment`` overrides the configured Model Router deployment, so the
        same keyless transport can call a *named* model (e.g. ``gpt-5.4-nano``)
        for the fan-out/single-model arms of the live arena. When omitted, the
        configured ``model-router`` deployment picks the model per prompt.

        ``provider`` selects the call surface. ``"openai"`` (default) uses the
        Azure OpenAI ``chat/completions`` route (Model Router + gpt-5.x).
        ``"foundry"`` routes through the Azure AI **Model Inference** endpoint,
        the surface partner/OSS deployments (DeepSeek, Mistral, Cohere, Llama,
        Phi, xAI, Moonshot) answer on. Both live on the same Foundry resource.
        """

        if not self.config.credentialed:
            raise RuntimeError(
                "AzureModelRouterClient is not credentialed: set "
                f"{FOUNDRY_LIVE_ENV_VARS['endpoint'][0]} and "
                f"{FOUNDRY_LIVE_ENV_VARS['deployment'][0]}, then either "
                f"{FOUNDRY_LIVE_ENV_VARS['api_key'][0]} (key auth) or sign in with "
                "Microsoft Entra ID (az login / managed identity, "
                f"{FOUNDRY_LIVE_ENV_VARS['auth_mode'][0]}=entra)."
            )
        target = deployment or str(self.config.deployment)
        messages = _messages_for(task)
        if str(provider or "").strip().lower() in FOUNDRY_PROVIDER_ALIASES:
            assert_provider_benchmark_safe(
                provider, run_mode="benchmark" if self.benchmark_mode else "smoke"
            )
            return self._complete_foundry(target, messages)
        client = self._sdk_client()
        # 5-series/reasoning deployments require `max_completion_tokens` and reject
        # a custom `temperature`; the Model Router accepts the same shape, so one
        # uniform call works for every deployment.
        kwargs: dict[str, Any] = {
            "model": target,
            "messages": messages,
            "max_completion_tokens": self.max_output_tokens,
        }
        if self.temperature is not None:
            kwargs["temperature"] = self.temperature
        response = client.chat.completions.create(**kwargs)
        return RouterOutcome(
            model=_response_model(response) or target,
            usage=_usage_from_response(response),
            provenance="live",
            content=_response_text(response),
        )

    def _complete_foundry(
        self, deployment: str, messages: list[dict[str, str]]
    ) -> RouterOutcome:
        """Call a partner deployment via the Azure AI Model Inference surface."""

        client = self._inference_sdk_client()
        response = client.complete(
            model=deployment,
            messages=messages,
            max_tokens=self.max_output_tokens,
        )
        return RouterOutcome(
            model=_response_model(response) or deployment,
            usage=_usage_from_response(response),
            provenance="live",
            content=_response_text(response),
        )

    def _sdk_client(self) -> Any:
        if self.sdk_client is not None:
            return self.sdk_client
        try:
            from openai import AzureOpenAI
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise RuntimeError(
                "The Azure OpenAI SDK is not installed. Install the live extra "
                "with `pip install foundry-cost-router[foundry]` (or `pip install "
                "openai`) to make live measured calls."
            ) from exc
        common = {
            "azure_endpoint": str(self.config.endpoint),
            "api_version": self.config.resolved_api_version,
            # The runner is the sole retry owner: one reserved trace attempt must
            # equal exactly one outbound HTTP request, so SDK-level retries are
            # disabled. Hidden transport retries would break the 1-attempt =
            # 1-request accounting and the budget reservation contract.
            "max_retries": 0,
        }
        common["timeout"] = (self.timeouts or TransportTimeouts()).to_httpx()
        if self.config.auth_method == "entra":
            provider = self.token_provider or self._entra_token_provider()
            self.sdk_client = AzureOpenAI(azure_ad_token_provider=provider, **common)
        else:
            self.sdk_client = AzureOpenAI(api_key=str(self.config.api_key), **common)
        return self.sdk_client

    def _inference_sdk_client(self) -> Any:
        """Lazily build (and cache) an Azure AI Inference ``ChatCompletionsClient``.

        Injected via ``inference_client`` in tests. Uses the same auth choice as
        the OpenAI path: an API key when configured, otherwise a Microsoft Entra
        ID credential scoped to the data plane. Imported lazily so the default
        offline path never needs ``azure-ai-inference``.
        """

        if self.inference_client is not None:
            return self.inference_client
        endpoint = self.config.resolved_inference_endpoint
        if not endpoint:
            raise RuntimeError(
                "No Azure AI Model Inference endpoint is configured for partner "
                "(provider=foundry) models. Set AZURE_AI_FOUNDRY_INFERENCE_ENDPOINT "
                "or a resolvable AZURE_AI_FOUNDRY_ENDPOINT on a Foundry "
                "(kind=AIServices) resource."
            )
        try:
            from azure.ai.inference import ChatCompletionsClient
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise RuntimeError(
                "Partner (provider=foundry) models need the azure-ai-inference "
                "package. Install the live extra with `pip install "
                "foundry-cost-router[foundry]` (or `pip install azure-ai-inference`)."
            ) from exc
        if self.config.auth_method == "entra":
            credential = self._entra_credential()
            self.inference_client = ChatCompletionsClient(
                endpoint=endpoint,
                credential=credential,
                credential_scopes=[self.config.resolved_token_scope],
            )
        else:
            try:
                from azure.core.credentials import AzureKeyCredential
            except ImportError as exc:  # pragma: no cover - depends on optional extra
                raise RuntimeError(
                    "Partner (provider=foundry) key auth needs azure-core. Install "
                    "`pip install foundry-cost-router[foundry]`."
                ) from exc
            self.inference_client = ChatCompletionsClient(
                endpoint=endpoint,
                credential=AzureKeyCredential(str(self.config.api_key)),
            )
        return self.inference_client

    def _entra_token_provider(self) -> Callable[[], str]:
        """Build a bearer-token provider from the ambient Azure identity.

        Uses ``DefaultAzureCredential`` (``az login``, managed identity,
        environment credentials, …) scoped to ``config.resolved_token_scope``.
        Imported lazily so the default offline path never needs ``azure-identity``.
        """

        try:
            from azure.identity import get_bearer_token_provider
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise RuntimeError(
                "Microsoft Entra ID auth needs the azure-identity package. Install "
                "the live extra with `pip install foundry-cost-router[foundry]` "
                "(or `pip install azure-identity`), then run `az login`."
            ) from exc
        return get_bearer_token_provider(
            self._entra_credential(), self.config.resolved_token_scope
        )

    def _entra_credential(self) -> Any:
        """Return a ``DefaultAzureCredential`` (az login / managed identity / env).

        Shared by the Azure OpenAI token provider and the Azure AI Inference
        client. Imported lazily so the default offline path never needs
        ``azure-identity``.
        """

        try:
            from azure.identity import DefaultAzureCredential
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise RuntimeError(
                "Microsoft Entra ID auth needs the azure-identity package. Install "
                "the live extra with `pip install foundry-cost-router[foundry]` "
                "(or `pip install azure-identity`), then run `az login`."
            ) from exc
        return DefaultAzureCredential()


def measured_router_summary(
    workload: Mapping[str, Mapping[str, Any]],
    signals: Mapping[str, Mapping[str, Mapping[str, Any]]],
    policy: PolicyTable,
    pricing: PricingTable,
    *,
    client: MeasuringRouterClient,
    grader: Callable[[str, Mapping[str, Any], RouterOutcome], bool] | None = None,
    model_aliases: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Score a live/recorded Model Router run on **real** token usage.

    For each task the ``client`` returns a :class:`RouterOutcome`; cost is that
    outcome's real usage priced by ``pricing`` (not the synthetic ``task[tokens]``
    the offline arms use). Coverage is measured only when a ``grader`` is
    supplied; otherwise it is the offline signal projection for the chosen model,
    and when the chosen model has no signal row (e.g. a genuinely captured real
    model), coverage is ``None`` and ``labels.coverage_basis = "ungraded"`` —
    spend is measured, quality is not.

    ``labels.measured`` is ``true`` only when every outcome's provenance is
    ``live`` — a fresh measurement. ``model_aliases`` maps a provider model name
    (e.g. ``gpt-4o``) onto a pricing/signals key when they differ.
    """

    total = 0.0
    counted = 0
    graded = 0
    accepted = 0
    coverable = 0
    model_counts: dict[str, int] = {}
    provenances: set[str] = set()
    for task_id, task in workload.items():
        outcome = client.complete(task)
        provenances.add(outcome.provenance)
        counted += 1
        total += outcome.cost_usd(pricing, model_aliases=model_aliases)
        key = (model_aliases or {}).get(outcome.model, outcome.model)
        model_counts[key] = model_counts.get(key, 0) + 1
        if grader is not None:
            graded += 1
            if grader(str(task_id), task, outcome):
                accepted += 1
        else:
            row = signals.get(str(task_id), {}).get(key)
            if row is not None:
                coverable += 1
                if is_clean(row):
                    accepted += 1
    coverage_measured = grader is not None
    if coverage_measured:
        coverage_basis = "graded"
        denom = counted
    elif coverable > 0:
        coverage_basis = "offline-projection"
        denom = coverable
    else:
        # A genuinely captured model has no offline signal row to project against,
        # so quality is honestly *ungraded* here: spend is measured, but whether
        # each answer was correct needs a grader the caller supplies.
        coverage_basis = "ungraded"
        denom = 0
    coverage = (accepted / denom) if denom else None
    provenance = _combine_provenance(provenances)
    measured = counted > 0 and provenance == "live"
    return {
        "total_cost_usd": round(total, 6),
        "coverage": coverage,
        "tasks": counted,
        "accepted": accepted,
        "graded": graded,
        "coverable": coverable,
        "avg_usd_per_task": round(total / counted, 6) if counted else 0.0,
        "model_counts": model_counts,
        "selection": "azure-model-router",
        # Every amount above is derived from a Model Router deployment, so it
        # inherits the pricing-incompleteness disclosure. It travels with the
        # summary so no downstream publisher can drop it.
        "router_cost_disclosure": router_cost_disclosure(),
        "labels": {
            "measured": measured,
            "spend_source": "provider-usage",
            "provenance": provenance,
            "coverage_measured": coverage_measured,
            "coverage_basis": coverage_basis,
        },
    }


def load_recorded_usage(path: Path | str) -> dict[str, RouterOutcome]:
    """Load a recorded ``task_id -> {model, usage}`` snapshot as outcomes.

    Accepts ``{"outcomes": {...}}`` or a bare mapping. Each entry becomes a
    :class:`RouterOutcome`; provenance defaults to ``recorded`` (per entry or the
    file's top-level ``labels.provenance``) so replays never masquerade as fresh
    measurements.
    """

    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, Mapping):
        raise ValueError("recorded usage file must be a JSON object")
    default_prov = "recorded"
    labels = data.get("labels")
    if isinstance(labels, Mapping) and labels.get("provenance"):
        default_prov = str(labels["provenance"])
    raw = data.get("outcomes", data)
    if not isinstance(raw, Mapping):
        raise ValueError("recorded usage 'outcomes' must be a mapping")
    outcomes: dict[str, RouterOutcome] = {}
    for task_id, entry in raw.items():
        if task_id in {"labels", "outcomes", "version", "_note"}:
            continue
        if not isinstance(entry, Mapping) or "model" not in entry:
            continue
        usage = entry.get("usage") or {}
        outcomes[str(task_id)] = RouterOutcome(
            model=str(entry["model"]),
            usage={k: float(v) for k, v in usage.items()},
            provenance=str(entry.get("provenance", default_prov)),
        )
    return outcomes


_CAPTURE_NOTE = (
    "CAPTURED LIVE from an Azure AI Foundry Model Router call: each entry is the "
    "real model the router picked plus the real token 'usage' it billed. Replaying "
    "this snapshot is honestly labelled provenance=recorded / measured=false — a "
    "captured measurement, not a fresh one. Re-capture with "
    "`cost-router foundry live --live --capture <path>`."
)


def capture_recorded_usage(
    workload: Mapping[str, Mapping[str, Any]],
    client: MeasuringRouterClient,
    *,
    resource: Mapping[str, Any] | None = None,
    note: str | None = None,
    normalize: bool = True,
) -> dict[str, Any]:
    """Build a recorded snapshot from a **real** router client — the inverse of
    :func:`load_recorded_usage`.

    Instead of replaying a hand-authored file, this runs a live client (typically
    :class:`AzureModelRouterClient`) over prompt-bearing tasks and records the
    genuine ``task_id -> {model, usage}`` result, so the snapshot the repo ships
    is real Azure output rather than an illustrative mock. Every entry is stamped
    ``provenance = recorded`` — the artifact is a *recording*, so a later replay of
    it is honestly not a fresh measurement; the top-level ``captured_from = live``
    label is what records that its source was a real Azure call. Model ids are
    normalized (``gpt-5.4-2026-03-05`` → ``gpt-5.4``) so they price against a
    stable pricing row. The file's top-level ``labels`` stay ``measured = false``
    for the same reason.
    """

    outcomes: dict[str, Any] = {}
    for task_id in sorted(workload):
        outcome = client.complete(workload[task_id])
        outcomes[str(task_id)] = {
            "model": normalize_model_name(outcome.model) if normalize else outcome.model,
            "usage": {k: float(v) for k, v in outcome.usage.items()},
            "provenance": "recorded",
        }
    snapshot: dict[str, Any] = {
        "version": 1,
        "_note": note or _CAPTURE_NOTE,
        "captured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "labels": {"measured": False, "provenance": "recorded", "captured_from": "live"},
    }
    if resource:
        snapshot["resource"] = dict(resource)
    snapshot["outcomes"] = outcomes
    return snapshot


def _messages_for(task: Mapping[str, Any]) -> list[dict[str, str]]:
    existing = task.get("messages")
    if isinstance(existing, list) and existing:
        return [dict(message) for message in existing]
    prompt = _extract_prompt(task)
    if not prompt:
        raise ValueError(
            "task has no prompt to send: add a 'prompt' or 'messages' field. The "
            "bundled synthetic telemetry has none, so it cannot be measured live."
        )
    messages: list[dict[str, str]] = []
    system = task.get("system")
    if isinstance(system, str) and system.strip():
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    return messages


def _extract_prompt(task: Mapping[str, Any]) -> str | None:
    for field_name in PROMPT_FIELDS:
        value = task.get(field_name)
        if isinstance(value, str) and value.strip():
            return value
    return None


def _usage_from_response(response: Any) -> dict[str, float]:
    usage = getattr(response, "usage", None)
    if usage is None and isinstance(response, Mapping):
        usage = response.get("usage")
    prompt_tokens = _usage_field(usage, "prompt_tokens")
    completion_tokens = _usage_field(usage, "completion_tokens")
    cached = _nested_usage_field(usage, "prompt_tokens_details", "cached_tokens")
    reasoning = _nested_usage_field(usage, "completion_tokens_details", "reasoning_tokens")
    return {
        "input": prompt_tokens,
        "cached": min(cached, prompt_tokens),
        "output": answer_tokens(
            prompt_tokens, completion_tokens, reasoning, _usage_field(usage, "total_tokens")
        ),
        "reasoning": reasoning,
    }


def _response_model(response: Any) -> str | None:
    model = getattr(response, "model", None)
    if model is None and isinstance(response, Mapping):
        model = response.get("model")
    return str(model) if model else None


def _response_text(response: Any) -> str | None:
    """Extract the assistant message text from a chat-completions response.

    Reads ``choices[0].message.content`` across the SDK object shape and the
    plain-mapping shape (used by fakes/recorded fixtures). Returns ``None`` when
    no textual content is present so the caller records the cell as ungraded
    rather than grading empty output.
    """

    choices = getattr(response, "choices", None)
    if choices is None and isinstance(response, Mapping):
        choices = response.get("choices")
    if not choices:
        return None
    first = choices[0]
    message = getattr(first, "message", None)
    if message is None and isinstance(first, Mapping):
        message = first.get("message")
    content = getattr(message, "content", None)
    if content is None and isinstance(message, Mapping):
        content = message.get("content")
    if content is None:
        return None
    text = str(content)
    return text if text.strip() else None


def _usage_field(usage: Any, name: str) -> float:
    if usage is None:
        return 0.0
    value = getattr(usage, name, None)
    if value is None and isinstance(usage, Mapping):
        value = usage.get(name)
    return _to_float(value)


def _nested_usage_field(usage: Any, group: str, name: str) -> float:
    if usage is None:
        return 0.0
    details = getattr(usage, group, None)
    if details is None and isinstance(usage, Mapping):
        details = usage.get(group)
    return _usage_field(details, name)


def _combine_provenance(provenances: set[str]) -> str:
    if not provenances:
        return "none"
    if provenances == {"live"}:
        return "live"
    if len(provenances) == 1:
        return next(iter(provenances))
    return "mixed"


def _mask_secret(value: str | None) -> str:
    if not value:
        return "missing"
    tail = value[-4:] if len(value) >= 4 else value
    return f"set (****{tail})"


def _redact_endpoint(value: str | None) -> str | None:
    if not value:
        return None
    from urllib.parse import urlsplit

    parts = urlsplit(value)
    if parts.scheme and parts.netloc:
        return f"{parts.scheme}://{parts.netloc}"
    return "set"


def _to_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _first_env(env: Mapping[str, str], names: Sequence[str]) -> str | None:
    for name in names:
        value = env.get(name)
        if value:
            return value
    return None
