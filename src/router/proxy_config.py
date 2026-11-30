"""Validated configuration presets for the local-first cost-aware routing proxy.

Presets describe ordered escalation tiers (for example local Ollama or Apple
Silicon MLX first, escalating to optional cloud tiers only when configured and
needed). Presets are pure data plus validation: they perform no network I/O and
never hold raw credentials — API keys are referenced strictly by environment
variable name (``api_key_env``) and forbidden secret keys are rejected at load
time.
"""

from __future__ import annotations

import math
import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

from .pricing import PricingTable, TokenRates

PROXY_PRESET_SCHEMA_VERSION = 1

FORBIDDEN_SECRET_KEYS: frozenset[str] = frozenset(
    {
        "api_key",
        "access_token",
        "bearer_token",
        "client_secret",
        "password",
        "connection_string",
        "token",
        "secret",
        "secret_key",
        "sas_token",
        "auth_token",
        "private_key",
    }
)

_NORMALIZED_FORBIDDEN_SECRET_KEYS: frozenset[str] = frozenset(
    re.sub(r"[^a-z0-9]", "", key.lower()) for key in FORBIDDEN_SECRET_KEYS
)

SUPPORTED_PROVIDERS: frozenset[str] = frozenset(
    {
        "ollama",
        "mlx",
        "openai_compatible",
        "azure_openai",
        "stub",
    }
)

_ZERO_RATES = TokenRates(0.0, 0.0, 0.0, 0.0)
_RATE_FIELDS: tuple[str, ...] = ("input", "cached", "output", "reasoning")
_ENV_VAR_NAME_RE = re.compile(r"^[A-Z_][A-Z0-9_]*$")
_ALLOWED_PRESET_KEYS: frozenset[str] = frozenset(
    {
        "schema_version",
        "name",
        "title",
        "description",
        "default_budget_usd",
        "default_max_request_usd",
        "targets",
        "verification",
    }
)
_ALLOWED_TARGET_KEYS: frozenset[str] = frozenset(
    {
        "tier",
        "provider",
        "model",
        "base_url",
        "api_key_env",
        "base_url_env",
        "model_env",
        "api_version",
        "timeout_s",
        "local",
        "optional",
        "rates",
    }
)
_ALLOWED_VERIFICATION_KEYS: frozenset[str] = frozenset(
    {
        "require_non_empty",
        "min_content_chars",
        "validate_json_response_format",
        "escalate_http_statuses",
        "escalate_on_refusal_phrases",
    }
)


class ProxyConfigError(ValueError):
    """Raised when a proxy preset is missing, malformed, or unsafe."""


@dataclass(frozen=True)
class ProxyVerificationPolicy:
    """Rules determining when a tier response is accepted or escalated."""

    require_non_empty: bool = True
    min_content_chars: int = 1
    validate_json_response_format: bool = True
    escalate_http_statuses: tuple[int, ...] = (408, 429, 500, 502, 503, 504)
    escalate_on_refusal_phrases: tuple[str, ...] = ()


@dataclass(frozen=True)
class ProxyTarget:
    """One escalation tier in a proxy routing preset."""

    tier: str
    provider: str
    model: str
    base_url: str
    api_key_env: str | None = None
    base_url_env: str | None = None
    model_env: str | None = None
    api_version: str | None = None
    timeout_s: float = 30.0
    local: bool = False
    optional: bool = False
    rates: TokenRates = _ZERO_RATES

    def resolved_base_url(self, env: Mapping[str, str] | None = None) -> str:
        """Resolve the effective base URL, preferring ``base_url_env`` if set."""

        source = os.environ if env is None else env
        if self.base_url_env:
            override = source.get(self.base_url_env)
            if override is not None and override.strip():
                return override.strip().rstrip("/")
        return self.base_url.strip().rstrip("/")

    def resolved_model(self, env: Mapping[str, str] | None = None) -> str:
        """Resolve the effective model identifier, preferring ``model_env`` if set."""

        source = os.environ if env is None else env
        if self.model_env:
            override = source.get(self.model_env)
            if override is not None and override.strip():
                return override.strip()
        return self.model.strip()

    def resolved_api_key(self, env: Mapping[str, str] | None = None) -> str | None:
        """Resolve the API key from ``api_key_env``, or ``None`` when unset/blank."""

        if not self.api_key_env:
            return None
        source = os.environ if env is None else env
        value = source.get(self.api_key_env)
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    def is_configured(self, env: Mapping[str, str] | None = None) -> tuple[bool, str | None]:
        """Return ``(True, None)`` if this target can be invoked, else ``(False, reason)``."""

        if self.api_key_env and self.resolved_api_key(env) is None:
            return False, f"missing env {self.api_key_env}"
        base_url = self.resolved_base_url(env)
        if not base_url:
            return False, f"missing base_url (env {self.base_url_env})"
        try:
            _validate_base_url(base_url, where=f"target {self.tier!r} base_url")
        except ProxyConfigError as exc:
            return False, f"invalid base_url: {exc}"
        return True, None


@dataclass(frozen=True)
class ProxyPreset:
    """Validated multi-tier proxy configuration."""

    schema_version: int
    name: str
    title: str
    description: str
    default_budget_usd: float | None
    default_max_request_usd: float | None
    targets: tuple[ProxyTarget, ...]
    verification: ProxyVerificationPolicy

    def pricing_table(self, env: Mapping[str, str] | None = None) -> PricingTable:
        """Build a :class:`PricingTable` mapping static and resolved target models to rates."""

        models: dict[str, TokenRates] = {}
        for target in self.targets:
            if target.model:
                models[target.model] = target.rates
        for target in self.targets:
            resolved = target.resolved_model(env)
            if resolved:
                models[resolved] = target.rates
        return PricingTable(
            models=models,
            default=_ZERO_RATES,
            version=1,
            currency="USD",
        )

    def to_summary_dict(self, env: Mapping[str, str] | None = None) -> dict[str, Any]:
        """Return a JSON-serializable summary without leaking any secret values."""

        target_summaries: list[dict[str, Any]] = []
        for target in self.targets:
            configured, skip_reason = target.is_configured(env)
            target_summaries.append(
                {
                    "tier": target.tier,
                    "provider": target.provider,
                    "model": target.resolved_model(env),
                    "base_url": _sanitize_url_for_display(target.resolved_base_url(env)),
                    "api_key_env": target.api_key_env,
                    "base_url_env": target.base_url_env,
                    "model_env": target.model_env,
                    "api_version": target.api_version,
                    "timeout_s": target.timeout_s,
                    "local": target.local,
                    "optional": target.optional,
                    "configured": configured,
                    "skip_reason": skip_reason,
                    "rates": {
                        "input": target.rates.input,
                        "cached": target.rates.cached,
                        "output": target.rates.output,
                        "reasoning": target.rates.reasoning,
                    },
                }
            )
        return {
            "schema_version": self.schema_version,
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "default_budget_usd": self.default_budget_usd,
            "default_max_request_usd": self.default_max_request_usd,
            "targets": target_summaries,
            "verification": {
                "require_non_empty": self.verification.require_non_empty,
                "min_content_chars": self.verification.min_content_chars,
                "validate_json_response_format": self.verification.validate_json_response_format,
                "escalate_http_statuses": list(self.verification.escalate_http_statuses),
                "escalate_on_refusal_phrases": list(
                    self.verification.escalate_on_refusal_phrases
                ),
            },
        }


# --------------------------------------------------------------------------- #
# Validation helpers
# --------------------------------------------------------------------------- #


def _normalize_secret_key(key: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(key).lower())


def _has_url_userinfo(url: str) -> bool:
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return bool(parts.username or parts.password)


def _sanitize_url_for_display(url: str) -> str:
    """Strip any embedded credentials or query string while keeping scheme/host/path."""

    if not url:
        return ""
    try:
        parts = urlsplit(url)
    except ValueError:
        return "<invalid-url>"
    if not parts.scheme or not parts.hostname:
        if "@" in url or "?" in url or "#" in url:
            return "<invalid-url>"
        return url
    host = parts.hostname
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    try:
        port_num = parts.port
    except ValueError:
        return "<invalid-url>"
    port = f":{port_num}" if port_num is not None else ""
    path = parts.path.rstrip("/")
    return f"{parts.scheme}://{host}{port}{path}"


def _scan_for_secrets(node: Any, *, source: str, path: str = "") -> None:
    if isinstance(node, Mapping):
        for key, value in node.items():
            normalized = _normalize_secret_key(key)
            where = f"{path}.{key}" if path else str(key)
            if normalized in _NORMALIZED_FORBIDDEN_SECRET_KEYS:
                raise ProxyConfigError(
                    f"{source}: forbidden secret key {where!r}; reference secrets via "
                    "environment variable names (such as api_key_env) instead"
                )
            _scan_for_secrets(value, source=source, path=where)
    elif isinstance(node, (list, tuple)):
        for index, item in enumerate(node):
            _scan_for_secrets(item, source=source, path=f"{path}[{index}]")
    elif isinstance(node, str) and "://" in node and _has_url_userinfo(node):
        where = path or "url"
        raise ProxyConfigError(
            f"{source}: URL at {where!r} embeds credentials; use api_key_env instead"
        )


def _reject_unknown_keys(
    raw: Mapping[Any, Any],
    allowed: frozenset[str],
    *,
    where: str,
) -> None:
    unknown = sorted(str(k) for k in raw if not isinstance(k, str) or k not in allowed)
    if unknown:
        raise ProxyConfigError(f"{where} has unknown key(s): {', '.join(unknown)}")


def _optional_env_var(value: Any, *, where: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ProxyConfigError(f"{where} must be a string or null")
    if not _ENV_VAR_NAME_RE.fullmatch(value):
        raise ProxyConfigError(
            f"{where} must be a valid environment variable name matching ^[A-Z_][A-Z0-9_]*$"
        )
    return value


def _require_non_empty_str(value: Any, *, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ProxyConfigError(f"{where} must be a non-empty string")
    return value.strip()


def _optional_str(value: Any, *, where: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ProxyConfigError(f"{where} must be a string or null")
    stripped = value.strip()
    return stripped or None


def _require_bool(value: Any, *, where: str) -> bool:
    if not isinstance(value, bool):
        raise ProxyConfigError(f"{where} must be a boolean")
    return value


def _require_finite_float(
    value: Any,
    *,
    where: str,
    minimum: float | None = None,
    strictly_positive: bool = False,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ProxyConfigError(f"{where} must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise ProxyConfigError(f"{where} must be finite")
    if strictly_positive and number <= 0.0:
        raise ProxyConfigError(f"{where} must be > 0, got {number}")
    if minimum is not None and number < minimum:
        raise ProxyConfigError(f"{where} must be >= {minimum}, got {number}")
    return number


def _optional_non_negative_float(value: Any, *, where: str) -> float | None:
    if value is None:
        return None
    return _require_finite_float(value, where=where, minimum=0.0)


def _validate_base_url(value: Any, *, where: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ProxyConfigError(f"{where} must be a string")
    cleaned = value.strip()
    if not cleaned:
        return ""
    try:
        parts = urlsplit(cleaned)
    except ValueError as exc:
        raise ProxyConfigError(f"{where} is not a valid URL: {exc}") from exc
    if parts.scheme.lower() not in {"http", "https"} or not parts.netloc or not parts.hostname:
        raise ProxyConfigError(
            f"{where} must be a valid http:// or https:// URL, "
            f"got {_sanitize_url_for_display(cleaned)!r}"
        )
    if parts.username or parts.password:
        raise ProxyConfigError(
            f"{where} must not embed credentials in the URL; use api_key_env instead"
        )
    try:
        _ = parts.port
    except ValueError as exc:
        raise ProxyConfigError(f"{where} has an invalid port: {exc}") from exc
    if parts.query or parts.fragment:
        raise ProxyConfigError(f"{where} must not include a query string or fragment")
    return cleaned.rstrip("/")


def _parse_rates(raw: Any, *, where: str) -> TokenRates:
    if raw is None:
        return _ZERO_RATES
    if not isinstance(raw, Mapping):
        raise ProxyConfigError(f"{where} must be a mapping")
    unknown = sorted(str(k) for k in raw if str(k) not in _RATE_FIELDS)
    if unknown:
        raise ProxyConfigError(f"{where} has unknown rate field(s): {', '.join(unknown)}")
    parsed = {
        field_name: _require_finite_float(
            raw.get(field_name, 0.0),
            where=f"{where}.{field_name}",
            minimum=0.0,
        )
        for field_name in _RATE_FIELDS
    }
    return TokenRates(
        input=parsed["input"],
        cached=parsed["cached"],
        output=parsed["output"],
        reasoning=parsed["reasoning"],
    )


def _parse_verification(raw: Any, *, where: str) -> ProxyVerificationPolicy:
    if raw is None:
        return ProxyVerificationPolicy()
    if not isinstance(raw, Mapping):
        raise ProxyConfigError(f"{where} must be a mapping")
    _reject_unknown_keys(raw, _ALLOWED_VERIFICATION_KEYS, where=where)
    defaults = ProxyVerificationPolicy()

    require_non_empty = _require_bool(
        raw.get("require_non_empty", defaults.require_non_empty),
        where=f"{where}.require_non_empty",
    )

    raw_min_chars = raw.get("min_content_chars", defaults.min_content_chars)
    if isinstance(raw_min_chars, bool) or not isinstance(raw_min_chars, int) or raw_min_chars < 0:
        raise ProxyConfigError(f"{where}.min_content_chars must be an integer >= 0")

    validate_json = _require_bool(
        raw.get("validate_json_response_format", defaults.validate_json_response_format),
        where=f"{where}.validate_json_response_format",
    )

    raw_statuses = raw.get("escalate_http_statuses", defaults.escalate_http_statuses)
    if isinstance(raw_statuses, (str, bytes)) or not isinstance(raw_statuses, Sequence):
        raise ProxyConfigError(f"{where}.escalate_http_statuses must be a list of HTTP statuses")
    statuses: list[int] = []
    for idx, code in enumerate(raw_statuses):
        if isinstance(code, bool) or not isinstance(code, int) or not 100 <= code <= 599:
            raise ProxyConfigError(
                f"{where}.escalate_http_statuses[{idx}] must be an HTTP status in [100, 599]"
            )
        statuses.append(code)

    raw_phrases = raw.get("escalate_on_refusal_phrases", defaults.escalate_on_refusal_phrases)
    if isinstance(raw_phrases, (str, bytes)) or not isinstance(raw_phrases, Sequence):
        raise ProxyConfigError(f"{where}.escalate_on_refusal_phrases must be a list of strings")
    phrases: list[str] = []
    for idx, phrase in enumerate(raw_phrases):
        if not isinstance(phrase, str) or not phrase.strip():
            raise ProxyConfigError(
                f"{where}.escalate_on_refusal_phrases[{idx}] must be a non-empty string"
            )
        phrases.append(phrase)

    return ProxyVerificationPolicy(
        require_non_empty=require_non_empty,
        min_content_chars=raw_min_chars,
        validate_json_response_format=validate_json,
        escalate_http_statuses=tuple(statuses),
        escalate_on_refusal_phrases=tuple(phrases),
    )


def _parse_target(raw: Any, *, where: str) -> ProxyTarget:
    if not isinstance(raw, Mapping):
        raise ProxyConfigError(f"{where} must be a mapping")
    _reject_unknown_keys(raw, _ALLOWED_TARGET_KEYS, where=where)

    tier = _require_non_empty_str(raw.get("tier"), where=f"{where}.tier")
    provider = _require_non_empty_str(raw.get("provider"), where=f"{where}.provider")
    if provider not in SUPPORTED_PROVIDERS:
        valid = ", ".join(sorted(SUPPORTED_PROVIDERS))
        raise ProxyConfigError(
            f"{where}.provider {provider!r} is not supported; expected one of: {valid}"
        )

    model = _require_non_empty_str(raw.get("model"), where=f"{where}.model")
    base_url = _validate_base_url(raw.get("base_url"), where=f"{where}.base_url")
    api_key_env = _optional_env_var(raw.get("api_key_env"), where=f"{where}.api_key_env")
    base_url_env = _optional_env_var(raw.get("base_url_env"), where=f"{where}.base_url_env")
    model_env = _optional_env_var(raw.get("model_env"), where=f"{where}.model_env")
    api_version = _optional_str(raw.get("api_version"), where=f"{where}.api_version")
    timeout_s = _require_finite_float(
        raw.get("timeout_s", 30.0),
        where=f"{where}.timeout_s",
        strictly_positive=True,
    )
    local = _require_bool(raw.get("local", False), where=f"{where}.local")
    optional = _require_bool(raw.get("optional", False), where=f"{where}.optional")
    rates = _parse_rates(raw.get("rates"), where=f"{where}.rates")

    return ProxyTarget(
        tier=tier,
        provider=provider,
        model=model,
        base_url=base_url,
        api_key_env=api_key_env,
        base_url_env=base_url_env,
        model_env=model_env,
        api_version=api_version,
        timeout_s=timeout_s,
        local=local,
        optional=optional,
        rates=rates,
    )


def validate_proxy_preset_dict(
    data: Mapping[str, Any],
    *,
    source: str = "<memory>",
) -> ProxyPreset:
    """Validate a raw mapping into a frozen :class:`ProxyPreset`."""

    if not isinstance(data, Mapping):
        raise ProxyConfigError(f"{source}: proxy preset must be a mapping at top level")

    _scan_for_secrets(data, source=source)
    _reject_unknown_keys(data, _ALLOWED_PRESET_KEYS, where=source)

    raw_version = data.get("schema_version")
    if isinstance(raw_version, bool) or raw_version != PROXY_PRESET_SCHEMA_VERSION:
        raise ProxyConfigError(
            f"{source}: schema_version must be {PROXY_PRESET_SCHEMA_VERSION}, "
            f"got {raw_version!r}"
        )

    name = _require_non_empty_str(data.get("name"), where=f"{source}.name")
    title = _require_non_empty_str(data.get("title"), where=f"{source}.title")
    description = _require_non_empty_str(data.get("description"), where=f"{source}.description")

    default_budget_usd = _optional_non_negative_float(
        data.get("default_budget_usd"),
        where=f"{source}.default_budget_usd",
    )
    default_max_request_usd = _optional_non_negative_float(
        data.get("default_max_request_usd"),
        where=f"{source}.default_max_request_usd",
    )

    raw_targets = data.get("targets")
    if (
        isinstance(raw_targets, (str, bytes))
        or not isinstance(raw_targets, Sequence)
        or len(raw_targets) == 0
    ):
        raise ProxyConfigError(f"{source}.targets must be a non-empty list")

    targets: list[ProxyTarget] = []
    seen_tiers: set[str] = set()
    for index, raw_target in enumerate(raw_targets):
        target = _parse_target(raw_target, where=f"{source}.targets[{index}]")
        if target.tier in seen_tiers:
            raise ProxyConfigError(f"{source}: duplicate target tier {target.tier!r}")
        seen_tiers.add(target.tier)
        targets.append(target)

    verification = _parse_verification(
        data.get("verification"),
        where=f"{source}.verification",
    )

    return ProxyPreset(
        schema_version=PROXY_PRESET_SCHEMA_VERSION,
        name=name,
        title=title,
        description=description,
        default_budget_usd=default_budget_usd,
        default_max_request_usd=default_max_request_usd,
        targets=tuple(targets),
        verification=verification,
    )


# --------------------------------------------------------------------------- #
# Built-in preset discovery and loading
# --------------------------------------------------------------------------- #


def _builtin_presets_dir() -> Traversable:
    return resources.files("policy").joinpath("presets")


def list_builtin_presets() -> tuple[str, ...]:
    """Return sorted names of built-in proxy presets shipped with the ``policy`` package."""

    presets_dir = _builtin_presets_dir()
    if not presets_dir.is_dir():
        return ()
    return tuple(
        sorted(
            entry.name[:-5]
            for entry in presets_dir.iterdir()
            if entry.is_file() and entry.name.endswith(".yaml")
        )
    )


def load_proxy_preset(name_or_path: str | Path) -> ProxyPreset:
    """Load and validate a proxy preset from a file path or built-in preset name."""

    candidate = Path(name_or_path)
    try:
        is_existing_file = candidate.is_file()
    except OSError:
        is_existing_file = False

    if is_existing_file:
        try:
            text = candidate.read_text(encoding="utf-8")
            data = yaml.safe_load(text)
        except (OSError, yaml.YAMLError) as exc:
            raise ProxyConfigError(
                f"failed to load proxy preset {candidate}: {exc}"
            ) from exc
        return validate_proxy_preset_dict(data, source=str(candidate))

    name = str(name_or_path).strip()
    available = list_builtin_presets()
    if name in available:
        resource = _builtin_presets_dir().joinpath(f"{name}.yaml")
        try:
            text = resource.read_text(encoding="utf-8")
            data = yaml.safe_load(text)
        except (OSError, yaml.YAMLError) as exc:
            raise ProxyConfigError(
                f"failed to load built-in proxy preset {name!r}: {exc}"
            ) from exc
        return validate_proxy_preset_dict(data, source=f"builtin:{name}")

    available_text = ", ".join(available) if available else "(none)"
    raise ProxyConfigError(
        f"proxy preset {str(name_or_path)!r} not found; "
        f"available built-in presets: {available_text}"
    )


__all__ = [
    "FORBIDDEN_SECRET_KEYS",
    "PROXY_PRESET_SCHEMA_VERSION",
    "SUPPORTED_PROVIDERS",
    "ProxyConfigError",
    "ProxyPreset",
    "ProxyTarget",
    "ProxyVerificationPolicy",
    "list_builtin_presets",
    "load_proxy_preset",
    "validate_proxy_preset_dict",
]
