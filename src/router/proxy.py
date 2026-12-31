"""OpenAI-compatible local-first cost-aware routing proxy server.

Built exclusively on the Python standard library (``http.server`` + ``urllib``)
plus existing repository modules: zero new third-party dependencies.

Endpoints
---------
``GET  /healthz``              -> liveness, active preset, and budget snapshot.
``GET  /v1/models``            -> OpenAI-compatible model/tier list.
``GET  /v1/budget``            -> live cumulative & per-request budget state.
``POST /v1/chat/completions``  -> drop-in OpenAI chat completions cascade with
                                  pre-call budget gating, verification, and
                                  optional hash-chained JSONL audit ledger.
"""

from __future__ import annotations

import contextlib
import hmac
import http.client
import json
import os
import socket
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

from . import __version__
from .ledger.proxy import (
    ProxyJsonlLedger,
    ProxyLedgerRecord,
    verify_proxy_ledger,
)
from .ledger.record import stable_hash
from .pricing import TokenRates, answer_tokens, format_usd
from .proxy_budget import (
    BudgetExceededError,
    ProxyBudgetGate,
    estimate_max_cost_usd,
)
from .proxy_config import (
    ProxyPreset,
    ProxyTarget,
    ProxyVerificationPolicy,
    load_proxy_preset,
)

__all__ = [
    "CostAwareProxyService",
    "MAX_REQUEST_BODY_BYTES",
    "ProxyHttpResult",
    "SOCKET_TIMEOUT_S",
    "UpstreamResult",
    "UpstreamTransport",
    "make_proxy_server",
    "run_proxy_smoke",
    "serve_proxy",
    "urllib_transport",
]

_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
_DEFAULT_AZURE_API_VERSION = "2024-10-21"
_MAX_ERROR_BODY_BYTES = 8192
MAX_REQUEST_BODY_BYTES = 4 * 1024 * 1024
SOCKET_TIMEOUT_S = 30.0
_TRUTHY_HEADERS = frozenset({"1", "true", "yes"})
_ALLOWED_METHODS: dict[str, str] = {
    "/healthz": "GET",
    "/v1/models": "GET",
    "/v1/budget": "GET",
    "/v1/chat/completions": "POST",
}


@dataclass(frozen=True)
class ProxyHttpResult:
    """HTTP response returned by :meth:`CostAwareProxyService.dispatch`."""

    status: int
    payload: Any
    headers: dict[str, str] = field(default_factory=dict)
    media_type: str = "application/json"


@dataclass(frozen=True)
class UpstreamResult:
    """Outcome of one upstream HTTP call to a configured proxy target."""

    http_status: int
    payload: dict[str, Any] | None
    raw_body: str
    latency_ms: float
    error: str | None = None


UpstreamTransport = Callable[[ProxyTarget, dict[str, Any], Mapping[str, str]], UpstreamResult]


def _utc_now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _zero_usage() -> dict[str, int]:
    return {"input": 0, "cached": 0, "output": 0, "reasoning": 0}


def _openai_error(
    message: str,
    *,
    error_type: str,
    code: str | None = None,
    param: str | None = None,
) -> dict[str, Any]:
    return {
        "error": {
            "message": message,
            "type": error_type,
            "code": code,
            "param": param,
        }
    }


def _sanitize_error_text(text: str, secret: str | None) -> str:
    cleaned = text.strip()
    if secret:
        cleaned = cleaned.replace(secret, "[REDACTED]")
    if len(cleaned) > 512:
        cleaned = f"{cleaned[:509]}..."
    return cleaned


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse all upstream HTTP redirects to prevent credential leaks and SSRF."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        raise urllib.error.HTTPError(
            req.full_url,
            code,
            "upstream redirect refused",
            headers,
            fp,
        )


def _build_safe_opener(*, loopback: bool) -> urllib.request.OpenerDirector:
    """Build a restricted ``OpenerDirector`` supporting only HTTP/HTTPS without redirects."""

    opener = urllib.request.OpenerDirector()
    handlers: list[urllib.request.BaseHandler] = [
        urllib.request.HTTPHandler(),
        urllib.request.HTTPSHandler(),
        _NoRedirectHandler(),
        urllib.request.HTTPErrorProcessor(),
        urllib.request.HTTPDefaultErrorHandler(),
    ]
    if loopback:
        handlers.insert(0, urllib.request.ProxyHandler({}))
    for handler in handlers:
        opener.add_handler(handler)
    return opener


def _open_url(request: urllib.request.Request, *, timeout: float, hostname: str | None) -> Any:
    opener = _build_safe_opener(loopback=(hostname in _LOOPBACK_HOSTS))
    return opener.open(request, timeout=timeout)


def _validate_upstream_base_url(base_url: str) -> tuple[Any | None, str | None]:
    """Validate upstream ``base_url``; return ``(urlsplit_result, None)`` or ``(None, reason)``."""

    if not base_url:
        return None, "base_url is empty"
    if any(ch.isspace() or ord(ch) < 0x20 for ch in base_url):
        return None, "base_url contains whitespace or control characters"
    try:
        parts = urlsplit(base_url)
        _ = parts.port
    except ValueError as exc:
        return None, f"malformed base_url ({exc})"
    if parts.scheme.lower() not in {"http", "https"}:
        return None, "scheme must be http or https"
    if not parts.hostname:
        return None, "missing hostname"
    if parts.username is not None or parts.password is not None or "@" in parts.netloc:
        return None, "credentials in base_url are not allowed"
    if parts.query or parts.fragment or "?" in base_url or "#" in base_url:
        return None, "query string and fragment are not allowed in base_url"
    return parts, None


def urllib_transport(
    target: ProxyTarget,
    payload: dict[str, Any],
    env: Mapping[str, str],
) -> UpstreamResult:
    """Send one OpenAI-compatible chat completion POST via stdlib ``urllib``."""

    base_url = target.resolved_base_url(env)
    model = target.resolved_model(env)
    parts, url_error = _validate_upstream_base_url(base_url)
    if parts is None or url_error is not None:
        return UpstreamResult(
            http_status=0,
            payload=None,
            raw_body="",
            latency_ms=0.0,
            error=f"invalid_base_url: {url_error}",
        )

    api_key = target.resolved_api_key(env)
    headers: dict[str, str] = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    if target.provider == "azure_openai":
        api_version = target.api_version or _DEFAULT_AZURE_API_VERSION
        encoded_model = quote(model, safe="-._~")
        encoded_version = quote(api_version, safe="-._~")
        url = (
            f"{base_url}/openai/deployments/{encoded_model}/chat/completions"
            f"?api-version={encoded_version}"
        )
    else:
        url = (
            base_url
            if base_url.endswith("/chat/completions")
            else f"{base_url}/chat/completions"
        )

    encoded_body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=encoded_body, headers=headers, method="POST")
    if api_key:
        if target.provider == "azure_openai":
            request.add_unredirected_header("api-key", api_key)
        else:
            request.add_unredirected_header("Authorization", f"Bearer {api_key}")

    started = time.perf_counter()
    try:
        with _open_url(request, timeout=target.timeout_s, hostname=parts.hostname) as response:
            status = int(getattr(response, "status", 200))
            raw_body = response.read().decode("utf-8", errors="replace")
            if api_key:
                raw_body = raw_body.replace(api_key, "[REDACTED]")
            latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
            parsed = _parse_json_dict(raw_body)
            error = None if parsed is not None else "invalid_json_upstream_body"
            return UpstreamResult(
                http_status=status,
                payload=parsed,
                raw_body=raw_body,
                latency_ms=latency_ms,
                error=error,
            )
    except urllib.error.HTTPError as exc:
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        try:
            raw_bytes = exc.read(_MAX_ERROR_BODY_BYTES)
        except http.client.HTTPException as read_exc:
            return UpstreamResult(
                http_status=0,
                payload=None,
                raw_body="",
                latency_ms=latency_ms,
                error=f"transport_error: {type(read_exc).__name__}",
            )
        except OSError:
            raw_bytes = b""
        finally:
            with contextlib.suppress(OSError, http.client.HTTPException):
                exc.close()
        raw_body = raw_bytes.decode("utf-8", errors="replace")
        if api_key:
            raw_body = raw_body.replace(api_key, "[REDACTED]")
        parsed = _parse_json_dict(raw_body)
        return UpstreamResult(
            http_status=int(exc.code),
            payload=parsed,
            raw_body=raw_body,
            latency_ms=latency_ms,
            error=f"http_{int(exc.code)}",
        )
    except http.client.HTTPException as exc:
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return UpstreamResult(
            http_status=0,
            payload=None,
            raw_body="",
            latency_ms=latency_ms,
            error=f"transport_error: {type(exc).__name__}",
        )
    except urllib.error.URLError as exc:
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        if isinstance(exc.reason, TimeoutError):
            error_msg = "timeout"
        else:
            error_msg = f"transport_error: {_sanitize_error_text(str(exc.reason), api_key)}"
        return UpstreamResult(
            http_status=0,
            payload=None,
            raw_body="",
            latency_ms=latency_ms,
            error=error_msg,
        )
    except TimeoutError:
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return UpstreamResult(
            http_status=0,
            payload=None,
            raw_body="",
            latency_ms=latency_ms,
            error="timeout",
        )
    except OSError as exc:
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return UpstreamResult(
            http_status=0,
            payload=None,
            raw_body="",
            latency_ms=latency_ms,
            error=f"transport_error: {_sanitize_error_text(str(exc), api_key)}",
        )


def _parse_json_dict(raw_body: str) -> dict[str, Any] | None:
    if not raw_body:
        return None
    try:
        parsed = json.loads(raw_body)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _non_neg_int(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return 0
    integer = int(value)
    return integer if integer > 0 else 0


def _extract_usage(payload: dict[str, Any] | None) -> dict[str, int]:
    if not isinstance(payload, Mapping):
        return _zero_usage()
    raw_usage = payload.get("usage")
    if not isinstance(raw_usage, Mapping):
        return _zero_usage()

    prompt_tokens = _non_neg_int(raw_usage.get("prompt_tokens", raw_usage.get("input_tokens", 0)))
    completion_tokens = _non_neg_int(
        raw_usage.get("completion_tokens", raw_usage.get("output_tokens", 0))
    )
    prompt_details = raw_usage.get("prompt_tokens_details")
    raw_cached = _non_neg_int(
        prompt_details.get("cached_tokens", 0)
        if isinstance(prompt_details, Mapping)
        else raw_usage.get("cached_tokens", 0)
    )
    completion_details = raw_usage.get("completion_tokens_details")
    reasoning_tokens = _non_neg_int(
        completion_details.get("reasoning_tokens", 0)
        if isinstance(completion_details, Mapping)
        else raw_usage.get("reasoning_tokens", 0)
    )
    cached_tokens = min(raw_cached, prompt_tokens)
    output_tokens = answer_tokens(
        prompt_tokens, completion_tokens, reasoning_tokens,
        _non_neg_int(raw_usage.get("total_tokens")),
    )
    return {
        "input": prompt_tokens,
        "cached": cached_tokens,
        "output": output_tokens,
        "reasoning": reasoning_tokens,
    }


def _extract_content_text(raw_content: Any) -> str:
    if raw_content is None:
        return ""
    if isinstance(raw_content, str):
        return raw_content
    if isinstance(raw_content, list):
        parts: list[str] = []
        for item in raw_content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, Mapping):
                text = item.get("text")
                if isinstance(text, str):
                    parts.append(text)
        return "".join(parts)
    return str(raw_content)


def _verify_upstream_response(
    result: UpstreamResult,
    *,
    verification: ProxyVerificationPolicy,
    require_json: bool,
) -> str | None:
    """Return ``None`` if upstream response is accepted, else an escalation reason."""

    if result.http_status == 0:
        return result.error or "transport_error"
    if (
        result.http_status in verification.escalate_http_statuses
        or result.http_status < 200
        or result.http_status >= 300
    ):
        return f"http_{result.http_status}"

    payload = result.payload
    if not isinstance(payload, dict):
        return "malformed_response"
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        return "malformed_response"
    first_choice = choices[0]
    if not isinstance(first_choice, dict):
        return "malformed_response"
    message = first_choice.get("message")
    if not isinstance(message, dict):
        return "malformed_response"

    content = _extract_content_text(message.get("content"))
    has_tool_calls = bool(message.get("tool_calls") or message.get("function_call"))

    if (
        verification.require_non_empty
        and not has_tool_calls
        and len(content.strip()) < verification.min_content_chars
    ):
        return "empty_content"

    if require_json and verification.validate_json_response_format:
        if not has_tool_calls or content.strip():
            try:
                json.loads(content)
            except (json.JSONDecodeError, TypeError):
                return "invalid_json_response"

    if verification.escalate_on_refusal_phrases:
        lowered_content = content.lower()
        lowered_refusal = (
            message["refusal"].lower() if isinstance(message.get("refusal"), str) else ""
        )
        for phrase in verification.escalate_on_refusal_phrases:
            needle = phrase.lower()
            if needle in lowered_content or (lowered_refusal and needle in lowered_refusal):
                return "refusal_detected"

    return None


def _validate_positive_optional_int(value: Any, name: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _extract_origin_hostname(origin: str) -> str | None:
    raw = origin.strip()
    if not raw:
        return None
    try:
        parts = urlsplit(raw)
        _ = parts.port
    except ValueError:
        return None
    if parts.scheme.lower() not in {"http", "https"}:
        return None
    if parts.username is not None or parts.password is not None:
        return None
    return parts.hostname.lower() if parts.hostname else None


def _extract_host_header(host_header: str) -> str | None:
    raw = host_header.strip()
    if not raw or any(ch.isspace() or ch in {"/", "@", "?", "#"} for ch in raw):
        return None
    if raw.startswith("["):
        end = raw.find("]")
        if end == -1:
            return None
        host = raw[1:end]
        rest = raw[end + 1 :]
        if rest:
            if not rest.startswith(":"):
                return None
            port_str = rest[1:]
            if not port_str or not port_str.isascii() or not port_str.isdigit():
                return None
        return host.lower() if host else None
    if raw == "::1":
        return "::1"
    if ":" in raw:
        host, sep, port_str = raw.rpartition(":")
        if not sep or ":" in host or not host:
            return None
        if not port_str or not port_str.isascii() or not port_str.isdigit():
            return None
        return host.lower()
    return raw.lower()


class CostAwareProxyService:
    """OpenAI-compatible drop-in cost-aware cascade router with budget gate & ledger."""

    def __init__(
        self,
        preset: ProxyPreset,
        *,
        budget_gate: ProxyBudgetGate | None = None,
        ledger: ProxyJsonlLedger | None = None,
        transport: UpstreamTransport | None = None,
        env: Mapping[str, str] | None = None,
        measured: bool | None = None,
        auth_token: str | None = None,
        allow_remote_host: bool = False,
    ) -> None:
        self.preset = preset
        self.budget_gate = (
            budget_gate
            if budget_gate is not None
            else ProxyBudgetGate(
                max_budget_usd=preset.default_budget_usd,
                max_request_usd=preset.default_max_request_usd,
            )
        )
        self.ledger = ledger
        self._transport: UpstreamTransport = urllib_transport if transport is None else transport
        self._env: Mapping[str, str] | None = env
        self.measured: bool = (transport is None) if measured is None else bool(measured)
        cleaned_token = (
            auth_token.strip() if isinstance(auth_token, str) and auth_token.strip() else None
        )
        self.auth_token: str | None = cleaned_token
        self.allow_remote_host: bool = bool(allow_remote_host)
        self._ledger_lock = threading.Lock()

    def _effective_env(self) -> Mapping[str, str]:
        return os.environ if self._env is None else self._env

    def _is_authorized(self, norm_headers: Mapping[str, str] | None) -> bool:
        if self.auth_token is None:
            return True
        if norm_headers is None:
            return False
        raw_auth = norm_headers.get("authorization", "")
        scheme, sep, token = raw_auth.partition(" ")
        if not sep or scheme.lower() != "bearer":
            return False
        candidate = token.strip()
        if not candidate:
            return False
        return hmac.compare_digest(candidate.encode("utf-8"), self.auth_token.encode("utf-8"))

    def dispatch(
        self,
        method: str,
        path: str,
        body: bytes = b"",
        headers: Mapping[str, str] | None = None,
    ) -> ProxyHttpResult:
        """Route one HTTP request to the appropriate proxy endpoint."""

        route = urlsplit(path).path
        verb = method.upper()
        norm_headers = (
            {str(k).lower(): str(v).strip() for k, v in headers.items()}
            if headers is not None
            else None
        )

        if norm_headers is not None and not self.allow_remote_host:
            if "host" in norm_headers:
                extracted_host = _extract_host_header(norm_headers["host"])
                if extracted_host not in _LOOPBACK_HOSTS:
                    return ProxyHttpResult(
                        403,
                        _openai_error(
                            "Host header is not permitted in loopback mode",
                            error_type="invalid_request_error",
                            code="forbidden_host",
                        ),
                    )
            if "origin" in norm_headers:
                origin_host = _extract_origin_hostname(norm_headers["origin"])
                if origin_host not in _LOOPBACK_HOSTS:
                    return ProxyHttpResult(
                        403,
                        _openai_error(
                            "cross-origin requests are not permitted in loopback mode",
                            error_type="invalid_request_error",
                            code="forbidden_origin",
                        ),
                    )

        if self.auth_token is not None and route.startswith("/v1/"):
            if not self._is_authorized(norm_headers):
                return ProxyHttpResult(
                    401,
                    _openai_error(
                        "missing or invalid bearer token",
                        error_type="authentication_error",
                        code="unauthorized",
                    ),
                    headers={"WWW-Authenticate": "Bearer"},
                )

        expected_method = _ALLOWED_METHODS.get(route)
        if expected_method is None:
            return ProxyHttpResult(
                404,
                _openai_error(
                    f"unknown route: {route}",
                    error_type="invalid_request_error",
                    code="not_found",
                ),
            )
        if verb != expected_method:
            return ProxyHttpResult(
                405,
                _openai_error(
                    f"method {verb} not allowed for {route}",
                    error_type="invalid_request_error",
                    code="method_not_allowed",
                ),
                headers={"Allow": expected_method},
            )

        if norm_headers is not None and verb == "POST":
            media_type = norm_headers.get("content-type", "").split(";", 1)[0].strip().lower()
            if media_type != "application/json":
                return ProxyHttpResult(
                    415,
                    _openai_error(
                        "Content-Type must be application/json",
                        error_type="invalid_request_error",
                        code="unsupported_media_type",
                    ),
                )

        if route == "/healthz":
            return self._handle_healthz()
        if route == "/v1/models":
            return self._handle_models()
        if route == "/v1/budget":
            return self._handle_budget()
        return self._handle_chat_completions(body, norm_headers or {})

    def _handle_healthz(self) -> ProxyHttpResult:
        return ProxyHttpResult(
            200,
            {
                "status": "ok",
                "version": __version__,
                "preset": self.preset.name,
                "budget": self.budget_gate.snapshot().to_dict(),
            },
        )

    def _handle_budget(self) -> ProxyHttpResult:
        return ProxyHttpResult(200, self.budget_gate.snapshot().to_dict())

    def _handle_models(self) -> ProxyHttpResult:
        env = self._effective_env()
        seen: set[str] = set()
        entries: list[dict[str, Any]] = []

        def _add(model_id: str, owned_by: str) -> None:
            cleaned = model_id.strip()
            if not cleaned or cleaned in seen:
                return
            seen.add(cleaned)
            entries.append(
                {
                    "id": cleaned,
                    "object": "model",
                    "created": 0,
                    "owned_by": owned_by,
                }
            )

        _add("auto", "cost-router")
        _add("cost-aware", "cost-router")
        _add(self.preset.name, "cost-router")
        for target in self.preset.targets:
            _add(target.tier, target.provider)
            _add(target.resolved_model(env), target.provider)

        return ProxyHttpResult(200, {"object": "list", "data": entries})

    def _handle_chat_completions(
        self,
        body: bytes,
        headers: Mapping[str, str],
    ) -> ProxyHttpResult:
        if not body:
            return ProxyHttpResult(
                400,
                _openai_error(
                    "request body must be a non-empty JSON object",
                    error_type="invalid_request_error",
                    code="invalid_request",
                ),
            )
        try:
            parsed = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            return ProxyHttpResult(
                400,
                _openai_error(
                    f"invalid JSON request body: {exc}",
                    error_type="invalid_request_error",
                    code="invalid_json",
                ),
            )
        if not isinstance(parsed, dict):
            return ProxyHttpResult(
                400,
                _openai_error(
                    "request body must be a JSON object",
                    error_type="invalid_request_error",
                    code="invalid_request",
                ),
            )

        messages = parsed.get("messages")
        if (
            not isinstance(messages, list)
            or not messages
            or not all(isinstance(msg, dict) for msg in messages)
        ):
            return ProxyHttpResult(
                400,
                _openai_error(
                    "'messages' must be a non-empty list of message objects",
                    error_type="invalid_request_error",
                    code="invalid_messages",
                    param="messages",
                ),
            )

        stream = parsed.get("stream", False)
        if stream is True:
            return ProxyHttpResult(
                400,
                _openai_error(
                    "streaming (stream=true) is not supported by the cost-aware "
                    "verification proxy; omit stream or pass stream=false",
                    error_type="invalid_request_error",
                    code="unsupported_stream",
                    param="stream",
                ),
            )
        if stream is not None and not isinstance(stream, bool):
            return ProxyHttpResult(
                400,
                _openai_error(
                    "'stream' must be a boolean when provided",
                    error_type="invalid_request_error",
                    code="invalid_stream",
                    param="stream",
                ),
            )

        try:
            max_tokens = _validate_positive_optional_int(parsed.get("max_tokens"), "max_tokens")
            max_completion_tokens = _validate_positive_optional_int(
                parsed.get("max_completion_tokens"),
                "max_completion_tokens",
            )
        except ValueError as exc:
            param = "max_completion_tokens" if "max_completion_tokens" in str(exc) else "max_tokens"
            return ProxyHttpResult(
                400,
                _openai_error(
                    str(exc),
                    error_type="invalid_request_error",
                    code="invalid_max_tokens",
                    param=param,
                ),
            )

        effective_max_tokens: int | None
        if max_tokens is not None and max_completion_tokens is not None:
            effective_max_tokens = max(max_tokens, max_completion_tokens)
        else:
            effective_max_tokens = (
                max_tokens if max_tokens is not None else max_completion_tokens
            )

        raw_model = parsed.get("model")
        if raw_model is not None and not isinstance(raw_model, str):
            return ProxyHttpResult(
                400,
                _openai_error(
                    "'model' must be a string when provided",
                    error_type="invalid_request_error",
                    code="invalid_model",
                    param="model",
                ),
            )
        requested_model = (
            raw_model.strip() if isinstance(raw_model, str) and raw_model.strip() else "auto"
        )

        direct_matches = tuple(t for t in self.preset.targets if t.tier == requested_model)
        candidates: tuple[ProxyTarget, ...] = (
            direct_matches if direct_matches else self.preset.targets
        )

        norm_headers = {str(k).lower(): str(v).strip() for k, v in headers.items()}
        response_format = parsed.get("response_format")
        require_json = (
            isinstance(response_format, dict)
            and response_format.get("type") in {"json_object", "json_schema"}
        ) or (norm_headers.get("x-cost-router-require-json", "").lower() in _TRUTHY_HEADERS)

        env = self._effective_env()
        pricing_table = self.preset.pricing_table(env)
        request_id = f"req-{uuid.uuid4().hex[:16]}"
        captured_at = _utc_now_iso()
        request_hash = stable_hash(
            {
                "requested_model": requested_model,
                "messages": messages,
                "response_format": response_format,
                "max_tokens": effective_max_tokens,
            }
        )
        labels = {
            "measured": self.measured,
            "provenance": "proxy_live" if self.measured else "proxy_stub",
        }

        attempts: list[dict[str, Any]] = []
        total_cost_usd = 0.0
        initial_snap = self.budget_gate.snapshot()
        last_budget_gate_record: dict[str, Any] = {
            "allowed": True,
            "reserved_usd": 0.0,
            "spent_before_usd": initial_snap.spent_usd,
            "budget_cap_usd": initial_snap.cap_usd,
            "remaining_after_usd": initial_snap.remaining_usd,
            "reason": None,
        }

        for index, target in enumerate(candidates):
            resolved_model = target.resolved_model(env)
            configured, skip_reason = target.is_configured(env)
            if not configured:
                attempts.append(
                    {
                        "tier": target.tier,
                        "provider": target.provider,
                        "model": resolved_model,
                        "status": "skipped",
                        "http_status": None,
                        "latency_ms": 0.0,
                        "usage": _zero_usage(),
                        "cost_usd": 0.0,
                        "reason": skip_reason,
                    }
                )
                continue

            estimated_usd = estimate_max_cost_usd(messages, effective_max_tokens, target.rates)
            try:
                reservation = self.budget_gate.reserve(
                    estimated_usd,
                    already_spent_in_request_usd=total_cost_usd,
                )
            except BudgetExceededError as exc:
                snap = self.budget_gate.snapshot()
                blocked_record = {
                    "allowed": False,
                    "reserved_usd": estimated_usd,
                    "spent_before_usd": snap.spent_usd,
                    "budget_cap_usd": exc.cap_usd,
                    "remaining_after_usd": exc.remaining_usd,
                    "reason": exc.reason,
                }
                escalated = _is_escalated(attempts)
                sealed = self._append_ledger_record(
                    captured_at=captured_at,
                    request_id=request_id,
                    request_hash=request_hash,
                    requested_model=requested_model,
                    budget_gate=blocked_record,
                    attempts=attempts,
                    selected_tier=None,
                    selected_model=None,
                    escalated=escalated,
                    pricing=pricing_table,
                    labels=labels,
                )
                resp_headers = self._observability_headers(
                    attempts=attempts,
                    escalated=escalated,
                    total_cost_usd=total_cost_usd,
                    remaining_budget_usd=snap.remaining_usd,
                    ledger_hash=sealed.record_hash if sealed is not None else None,
                )
                return ProxyHttpResult(
                    status=429,
                    payload=_openai_error(
                        str(exc),
                        error_type="budget_exceeded",
                        code="budget_gate_blocked",
                        param=None,
                    ),
                    headers=resp_headers,
                )

            upstream_payload = dict(parsed)
            upstream_payload["model"] = resolved_model
            upstream_payload["stream"] = False

            settled = False
            try:
                result = self._transport(target, upstream_payload, env)
                usage = _extract_usage(result.payload)
                attempt_cost_usd = pricing_table.cost_usd(resolved_model, usage)
                has_usage = any(usage[k] > 0 for k in ("input", "cached", "output", "reasoning"))
                if has_usage or (200 <= result.http_status < 300):
                    snap = self.budget_gate.settle(reservation, attempt_cost_usd)
                else:
                    snap = self.budget_gate.release(reservation)
                settled = True
            finally:
                if not settled:
                    self.budget_gate.release(reservation)

            total_cost_usd = round(total_cost_usd + attempt_cost_usd, 6)
            last_budget_gate_record = {
                "allowed": True,
                "reserved_usd": reservation.reserved_usd,
                "spent_before_usd": reservation.spent_before_usd,
                "budget_cap_usd": reservation.cap_usd,
                "remaining_after_usd": snap.remaining_usd,
                "reason": None,
            }

            verify_reason = _verify_upstream_response(
                result,
                verification=self.preset.verification,
                require_json=require_json,
            )
            if verify_reason is None and result.payload is not None:
                attempts.append(
                    {
                        "tier": target.tier,
                        "provider": target.provider,
                        "model": resolved_model,
                        "status": "accepted",
                        "http_status": result.http_status,
                        "latency_ms": round(result.latency_ms, 2),
                        "usage": usage,
                        "cost_usd": attempt_cost_usd,
                        "reason": None,
                    }
                )
                escalated = _is_escalated(attempts)
                sealed = self._append_ledger_record(
                    captured_at=captured_at,
                    request_id=request_id,
                    request_hash=request_hash,
                    requested_model=requested_model,
                    budget_gate=last_budget_gate_record,
                    attempts=attempts,
                    selected_tier=target.tier,
                    selected_model=resolved_model,
                    escalated=escalated,
                    pricing=pricing_table,
                    labels=labels,
                )
                response_payload = dict(result.payload)
                response_payload.setdefault("id", f"chatcmpl-{request_id}")
                response_payload.setdefault("object", "chat.completion")
                response_payload.setdefault("created", int(time.time()))
                response_payload.setdefault("model", resolved_model)
                response_payload.setdefault(
                    "usage",
                    {
                        "prompt_tokens": usage["input"],
                        "completion_tokens": usage["output"] + usage["reasoning"],
                        "total_tokens": usage["input"] + usage["output"] + usage["reasoning"],
                    },
                )
                resp_headers = self._observability_headers(
                    attempts=attempts,
                    escalated=escalated,
                    total_cost_usd=total_cost_usd,
                    remaining_budget_usd=snap.remaining_usd,
                    ledger_hash=sealed.record_hash if sealed is not None else None,
                    selected_model=resolved_model,
                    selected_tier=target.tier,
                )
                return ProxyHttpResult(200, response_payload, headers=resp_headers)

            has_more_targets = index < len(candidates) - 1
            attempts.append(
                {
                    "tier": target.tier,
                    "provider": target.provider,
                    "model": resolved_model,
                    "status": "escalated" if has_more_targets else "failed",
                    "http_status": result.http_status,
                    "latency_ms": round(result.latency_ms, 2),
                    "usage": usage,
                    "cost_usd": attempt_cost_usd,
                    "reason": verify_reason or "verification_failed",
                }
            )

        escalated = _is_escalated(attempts)
        final_snap = self.budget_gate.snapshot()
        sealed = self._append_ledger_record(
            captured_at=captured_at,
            request_id=request_id,
            request_hash=request_hash,
            requested_model=requested_model,
            budget_gate=last_budget_gate_record,
            attempts=attempts,
            selected_tier=None,
            selected_model=None,
            escalated=escalated,
            pricing=pricing_table,
            labels=labels,
        )
        resp_headers = self._observability_headers(
            attempts=attempts,
            escalated=escalated,
            total_cost_usd=total_cost_usd,
            remaining_budget_usd=final_snap.remaining_usd,
            ledger_hash=sealed.record_hash if sealed is not None else None,
        )
        detail = _format_all_tiers_failed(self.preset.name, attempts)
        return ProxyHttpResult(
            status=503,
            payload=_openai_error(
                detail,
                error_type="service_unavailable",
                code="all_tiers_failed",
                param=None,
            ),
            headers=resp_headers,
        )

    def _append_ledger_record(
        self,
        *,
        captured_at: str,
        request_id: str,
        request_hash: str,
        requested_model: str,
        budget_gate: Mapping[str, Any],
        attempts: Sequence[Mapping[str, Any]],
        selected_tier: str | None,
        selected_model: str | None,
        escalated: bool,
        pricing: Any,
        labels: Mapping[str, Any],
    ) -> ProxyLedgerRecord | None:
        if self.ledger is None:
            return None
        record = ProxyLedgerRecord.build(
            captured_at=captured_at,
            request_id=request_id,
            request_hash=request_hash,
            preset_name=self.preset.name,
            requested_model=requested_model,
            budget_gate=budget_gate,
            attempts=attempts,
            selected_tier=selected_tier,
            selected_model=selected_model,
            escalated=escalated,
            pricing=pricing,
            labels=labels,
        )
        with self._ledger_lock:
            return self.ledger.append(record)

    def _observability_headers(
        self,
        *,
        attempts: Sequence[Mapping[str, Any]],
        escalated: bool,
        total_cost_usd: float,
        remaining_budget_usd: float | None,
        ledger_hash: str | None,
        selected_model: str | None = None,
        selected_tier: str | None = None,
    ) -> dict[str, str]:
        out: dict[str, str] = {}
        if selected_model is not None:
            out["X-Cost-Router-Selected-Model"] = selected_model
        if selected_tier is not None:
            out["X-Cost-Router-Selected-Tier"] = selected_tier
        executed_attempts = sum(1 for item in attempts if item.get("status") != "skipped")
        out["X-Cost-Router-Attempts"] = str(executed_attempts)
        out["X-Cost-Router-Escalated"] = "true" if escalated else "false"
        out["X-Cost-Router-Estimated-Cost-Usd"] = f"{total_cost_usd:.6f}"
        out["X-Cost-Router-Remaining-Budget-Usd"] = (
            f"{remaining_budget_usd:.6f}" if remaining_budget_usd is not None else "unlimited"
        )
        if ledger_hash is not None:
            out["X-Cost-Router-Ledger-Hash"] = ledger_hash
        out["X-Cost-Router-Measured"] = "true" if self.measured else "false"
        return out


def _is_escalated(attempts: Sequence[Mapping[str, Any]]) -> bool:
    return sum(1 for item in attempts if item.get("status") != "skipped") > 1


def _format_all_tiers_failed(preset_name: str, attempts: Sequence[Mapping[str, Any]]) -> str:
    if not attempts:
        return f"no proxy targets available for preset {preset_name!r}"
    parts: list[str] = []
    for item in attempts:
        tier = item.get("tier", "unknown")
        status = item.get("status", "failed")
        reason = item.get("reason") or status
        if status == "skipped":
            parts.append(f"{tier} (skipped: {reason})")
        else:
            parts.append(f"{tier} ({reason})")
    return f"all proxy tiers failed for preset {preset_name!r}: " + "; ".join(parts)


class _ProxyRequestHandler(BaseHTTPRequestHandler):
    """Adapts :class:`CostAwareProxyService` onto stdlib ``ThreadingHTTPServer``."""

    service: CostAwareProxyService
    server_version = "cost-router-proxy"
    protocol_version = "HTTP/1.1"

    def setup(self) -> None:
        super().setup()
        self.request.settimeout(SOCKET_TIMEOUT_S)

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler name
        self._respond("GET")

    def do_POST(self) -> None:  # noqa: N802 - stdlib handler name
        self._respond("POST")

    def do_PUT(self) -> None:  # noqa: N802 - stdlib handler name
        self._respond("PUT")

    def do_DELETE(self) -> None:  # noqa: N802 - stdlib handler name
        self._respond("DELETE")

    def do_PATCH(self) -> None:  # noqa: N802 - stdlib handler name
        self._respond("PATCH")

    def _write_result(self, result: ProxyHttpResult) -> None:
        if result.media_type.startswith("application/json"):
            data = json.dumps(result.payload).encode("utf-8")
        elif isinstance(result.payload, bytes):
            data = result.payload
        else:
            data = str(result.payload).encode("utf-8")
        self.send_response(result.status)
        self.send_header("Content-Type", result.media_type)
        self.send_header("Content-Length", str(len(data)))
        has_connection_hdr = any(k.lower() == "connection" for k in result.headers)
        if self.close_connection and not has_connection_hdr:
            self.send_header("Connection", "close")
        for header_name, header_value in result.headers.items():
            self.send_header(header_name, header_value)
        self.end_headers()
        self.wfile.write(data)

    def _respond(self, method: str) -> None:
        if self.headers.get_all("Transfer-Encoding"):
            self.close_connection = True
            self._write_result(
                ProxyHttpResult(
                    501,
                    _openai_error(
                        "Transfer-Encoding is not supported; send an explicit Content-Length",
                        error_type="invalid_request_error",
                        code="unsupported_transfer_encoding",
                    ),
                    headers={"Connection": "close"},
                )
            )
            return

        cl_headers = self.headers.get_all("Content-Length") or []
        if len(cl_headers) > 1:
            self.close_connection = True
            self._write_result(
                ProxyHttpResult(
                    400,
                    _openai_error(
                        "multiple Content-Length headers are not allowed",
                        error_type="invalid_request_error",
                        code="invalid_content_length",
                    ),
                    headers={"Connection": "close"},
                )
            )
            return

        length = 0
        if len(cl_headers) == 1:
            raw_length = cl_headers[0].strip()
            if not raw_length or not raw_length.isascii() or not raw_length.isdigit():
                self.close_connection = True
                self._write_result(
                    ProxyHttpResult(
                        400,
                        _openai_error(
                            "Content-Length must be a non-negative base-10 integer",
                            error_type="invalid_request_error",
                            code="invalid_content_length",
                        ),
                        headers={"Connection": "close"},
                    )
                )
                return
            length = int(raw_length)
            if length > MAX_REQUEST_BODY_BYTES:
                self.close_connection = True
                self._write_result(
                    ProxyHttpResult(
                        413,
                        _openai_error(
                            f"request body exceeds maximum allowed size of "
                            f"{MAX_REQUEST_BODY_BYTES} bytes",
                            error_type="invalid_request_error",
                            code="payload_too_large",
                        ),
                        headers={"Connection": "close"},
                    )
                )
                return

        if len(self.headers.get_all("Host") or []) > 1:
            self.close_connection = True
            self._write_result(
                ProxyHttpResult(
                    400,
                    _openai_error(
                        "multiple Host headers are not allowed",
                        error_type="invalid_request_error",
                        code="invalid_host",
                    ),
                    headers={"Connection": "close"},
                )
            )
            return

        try:
            body = self.rfile.read(length) if length > 0 else b""
        except TimeoutError:
            self.close_connection = True
            self._write_result(
                ProxyHttpResult(
                    408,
                    _openai_error(
                        "timed out while reading request body",
                        error_type="invalid_request_error",
                        code="request_timeout",
                    ),
                    headers={"Connection": "close"},
                )
            )
            return
        except OSError:
            self.close_connection = True
            return

        if len(body) < length:
            self.close_connection = True
            self._write_result(
                ProxyHttpResult(
                    400,
                    _openai_error(
                        "incomplete request body",
                        error_type="invalid_request_error",
                        code="invalid_content_length",
                    ),
                    headers={"Connection": "close"},
                )
            )
            return

        req_headers = {key.lower(): value for key, value in self.headers.items()}
        origin_headers = self.headers.get_all("Origin") or []
        if len(origin_headers) > 1:
            non_loopback = next(
                (o for o in origin_headers if _extract_origin_hostname(o) not in _LOOPBACK_HOSTS),
                origin_headers[0],
            )
            req_headers["origin"] = non_loopback
        ct_headers = self.headers.get_all("Content-Type") or []
        if len(ct_headers) > 1:
            req_headers["content-type"] = ", ".join(ct_headers)
        auth_headers = self.headers.get_all("Authorization") or []
        if len(auth_headers) > 1:
            req_headers["authorization"] = ", ".join(auth_headers)

        result = self.service.dispatch(method, self.path, body, req_headers)
        self._write_result(result)

    def log_message(self, *args: Any) -> None:  # noqa: D401 - silence default logging
        """Suppress default stderr request logging."""


class _IPv6ThreadingHTTPServer(ThreadingHTTPServer):
    address_family = socket.AF_INET6


def make_proxy_server(
    host: str = "127.0.0.1",
    port: int = 8787,
    *,
    service: CostAwareProxyService,
    allow_remote_host: bool = False,
) -> ThreadingHTTPServer:
    """Build (but do not start) a threaded HTTP proxy server on ``host:port``."""

    if host.strip().lower() not in _LOOPBACK_HOSTS:
        if not allow_remote_host:
            raise ValueError(
                f"refusing to bind proxy outside loopback ({host!r}); "
                "use 127.0.0.1/localhost/::1 or pass allow_remote_host=True with auth_token"
            )
        if not (service.auth_token and service.auth_token.strip()):
            raise ValueError(
                f"refusing to bind proxy on non-loopback host ({host!r}) without an "
                "auth_token; configure auth_token on CostAwareProxyService (or pass "
                "--auth-token-env via CLI)"
            )
    handler = type("ProxyRequestHandler", (_ProxyRequestHandler,), {"service": service})
    server_cls = _IPv6ThreadingHTTPServer if ":" in host else ThreadingHTTPServer
    return server_cls((host, port), handler)


def serve_proxy(
    *,
    preset: ProxyPreset,
    host: str = "127.0.0.1",
    port: int = 8787,
    budget_usd: float | None = None,
    max_request_usd: float | None = None,
    ledger_path: Path | None = None,
    allow_remote_host: bool = False,
    auth_token: str | None = None,
) -> int:
    """Start the OpenAI-compatible cost-aware routing proxy until interrupted."""

    cleaned_token = (
        auth_token.strip() if isinstance(auth_token, str) and auth_token.strip() else None
    )
    if host.strip().lower() not in _LOOPBACK_HOSTS:
        if not allow_remote_host:
            raise ValueError(
                f"refusing to bind proxy outside loopback ({host!r}); "
                "use 127.0.0.1/localhost/::1 or pass --allow-remote-host with --auth-token-env"
            )
        if not cleaned_token:
            raise ValueError(
                f"refusing to bind proxy on non-loopback host ({host!r}) without an "
                "auth_token; pass auth_token (or --auth-token-env via CLI)"
            )

    effective_budget = preset.default_budget_usd if budget_usd is None else budget_usd
    effective_max_request = (
        preset.default_max_request_usd if max_request_usd is None else max_request_usd
    )
    gate = ProxyBudgetGate(
        max_budget_usd=effective_budget,
        max_request_usd=effective_max_request,
    )
    ledger = ProxyJsonlLedger(ledger_path) if ledger_path is not None else None
    service = CostAwareProxyService(
        preset,
        budget_gate=gate,
        ledger=ledger,
        auth_token=cleaned_token,
        allow_remote_host=allow_remote_host,
    )
    httpd = make_proxy_server(
        host,
        port,
        service=service,
        allow_remote_host=allow_remote_host,
    )
    bound_host, bound_port = httpd.server_address[0], httpd.server_address[1]
    display_host = f"[{bound_host}]" if ":" in str(bound_host) else str(bound_host)

    budget_label = format_usd(effective_budget) if effective_budget is not None else "unlimited"
    req_label = (
        format_usd(effective_max_request) if effective_max_request is not None else "unlimited"
    )
    print(
        f"cost-router proxy listening on http://{display_host}:{bound_port}/v1",
        flush=True,
    )
    print(f"  preset : {preset.name} ({preset.title})", flush=True)
    print(f"  budget : cap={budget_label}  max_request={req_label}", flush=True)
    print(f"  ledger : {ledger_path if ledger_path is not None else 'disabled'}", flush=True)
    for target in preset.targets:
        configured, skip_reason = target.is_configured()
        status_note = "ready" if configured else f"skipped ({skip_reason})"
        locality = "local" if target.local else "cloud"
        print(
            f"  tier   : {target.tier} [{locality}/{target.provider}] "
            f"model={target.resolved_model()} ({status_note})",
            flush=True,
        )

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


# --------------------------------------------------------------------------- #
# Offline zero-key end-to-end smoke check
# --------------------------------------------------------------------------- #


class _SmokeUpstreamState:
    """Thread-safe behavior and call counter for an ephemeral loopback stub."""

    def __init__(self, *, role: str) -> None:
        self.role = role
        self._lock = threading.Lock()
        self.mode = "ok"
        self.calls: list[dict[str, Any]] = []

    def set_mode(self, mode: str) -> None:
        with self._lock:
            self.mode = mode

    def call_count(self) -> int:
        with self._lock:
            return len(self.calls)

    def handle_post(self, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        with self._lock:
            self.calls.append(body)
            mode = self.mode
            call_num = len(self.calls)

        model = str(body.get("model") or f"{self.role}-model")
        if mode == "http_503":
            return 503, {"error": {"message": f"{self.role} temporarily unavailable"}}
        if mode == "invalid_json":
            return 200, {
                "id": f"chatcmpl-{self.role}-{call_num}",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": model,
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "not json"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": 25,
                    "completion_tokens": 8,
                    "total_tokens": 33,
                },
            }

        if self.role == "frontier":
            content = json.dumps({"ok": True, "source": "frontier-stub"})
            usage = {"prompt_tokens": 120, "completion_tokens": 40, "total_tokens": 160}
        else:
            content = "Local tier-1 answer: 2 + 2 = 4."
            usage = {"prompt_tokens": 20, "completion_tokens": 12, "total_tokens": 32}
        return 200, {
            "id": f"chatcmpl-{self.role}-{call_num}",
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


def _make_stub_upstream_server(state: _SmokeUpstreamState) -> ThreadingHTTPServer:
    class _StubHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_POST(self) -> None:  # noqa: N802
            raw_length = self.headers.get("Content-Length")
            length = int(raw_length) if raw_length else 0
            raw_body = self.rfile.read(length) if length > 0 else b"{}"
            parsed = json.loads(raw_body.decode("utf-8")) if raw_body else {}
            status, payload = state.handle_post(parsed if isinstance(parsed, dict) else {})
            encoded = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, *args: Any) -> None:  # noqa: D401
            """Silence default stderr logging."""

    return ThreadingHTTPServer(("127.0.0.1", 0), _StubHandler)


def _start_server_thread(server: ThreadingHTTPServer) -> threading.Thread:
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return thread


def _smoke_post_json(
    url: str,
    payload: dict[str, Any],
) -> tuple[int, dict[str, str], dict[str, Any]]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=10.0) as response:
            status = int(response.status)
            headers = {k.lower(): v for k, v in response.headers.items()}
            body = json.loads(response.read().decode("utf-8"))
            return status, headers, body
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read(_MAX_ERROR_BODY_BYTES).decode("utf-8", errors="replace")
            headers = {k.lower(): v for k, v in exc.headers.items()}
            body = json.loads(raw) if raw else {}
            return int(exc.code), headers, body
        finally:
            with contextlib.suppress(OSError):
                exc.close()


def _bind_smoke_preset(
    preset: ProxyPreset,
    *,
    tier1_url: str,
    frontier_url: str,
) -> tuple[ProxyPreset, dict[str, str]]:
    """Bind a preset's targets to loopback stub URLs with zero live secrets."""

    smoke_env: dict[str, str] = {}
    adapted_targets: list[ProxyTarget] = []
    for idx, target in enumerate(preset.targets):
        target_url = tier1_url if idx == 0 else frontier_url
        if target.base_url_env:
            smoke_env[target.base_url_env] = target_url
        if target.api_key_env:
            smoke_env[target.api_key_env] = "local-stub-key"
        adapted_targets.append(
            target if target.base_url_env else replace(target, base_url=target_url)
        )
    if len(adapted_targets) == 1:
        adapted_targets.append(
            ProxyTarget(
                tier="smoke-frontier",
                provider="stub",
                model="smoke-frontier-model",
                base_url=frontier_url,
                timeout_s=10.0,
                local=False,
                optional=False,
                rates=TokenRates(input=2.50, cached=0.25, output=15.00, reasoning=15.00),
            )
        )
    return replace(preset, targets=tuple(adapted_targets)), smoke_env


def _ensure_priced_escalation_target(preset: ProxyPreset, frontier_url: str) -> ProxyPreset:
    """Guarantee a non-zero-cost escalation tier exists for the budget-gate check."""

    has_paid_escalation = any(
        (t.rates.input > 0.0 or t.rates.output > 0.0) for t in preset.targets[1:]
    )
    if has_paid_escalation:
        return preset
    tier1 = preset.targets[0]
    paid_tier2 = replace(
        preset.targets[1],
        base_url=frontier_url,
        rates=TokenRates(input=2.50, cached=0.25, output=15.00, reasoning=15.00),
    )
    return replace(preset, targets=(tier1, paid_tier2))


def run_proxy_smoke(
    *,
    preset_name: str = "ollama-to-frontier",
    ledger_path: Path | None = None,
) -> dict[str, Any]:
    """Run a zero-key offline end-to-end loopback HTTP smoke test of the proxy."""

    preset = load_proxy_preset(preset_name)
    tier1_state = _SmokeUpstreamState(role="local")
    frontier_state = _SmokeUpstreamState(role="frontier")

    servers: list[tuple[ThreadingHTTPServer, threading.Thread]] = []
    with contextlib.ExitStack() as stack:
        if ledger_path is None:
            tmp_dir = Path(
                stack.enter_context(tempfile.TemporaryDirectory(prefix="cost-router-proxy-smoke-"))
            )
            active_ledger_path = tmp_dir / "proxy-smoke.ledger.jsonl"
        else:
            active_ledger_path = Path(ledger_path)

        try:
            tier1_server = _make_stub_upstream_server(tier1_state)
            servers.append((tier1_server, _start_server_thread(tier1_server)))
            frontier_server = _make_stub_upstream_server(frontier_state)
            servers.append((frontier_server, _start_server_thread(frontier_server)))

            tier1_url = f"http://127.0.0.1:{tier1_server.server_address[1]}/v1"
            frontier_url = f"http://127.0.0.1:{frontier_server.server_address[1]}/v1"

            smoke_preset, smoke_env = _bind_smoke_preset(
                preset,
                tier1_url=tier1_url,
                frontier_url=frontier_url,
            )
            ledger = ProxyJsonlLedger(active_ledger_path)

            main_service = CostAwareProxyService(
                smoke_preset,
                budget_gate=ProxyBudgetGate(max_budget_usd=5.0, max_request_usd=1.0),
                ledger=ledger,
                transport=None,
                env=smoke_env,
                measured=False,
            )
            main_proxy = make_proxy_server("127.0.0.1", 0, service=main_service)
            servers.append((main_proxy, _start_server_thread(main_proxy)))
            main_url = (
                f"http://127.0.0.1:{main_proxy.server_address[1]}/v1/chat/completions"
            )

            # Scenario 1: Local Tier-1 clean hit (zero cost, 0 frontier calls).
            tier1_state.set_mode("ok")
            s1_status, s1_headers, _s1_body = _smoke_post_json(
                main_url,
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "What is 2 + 2?"}],
                    "max_tokens": 64,
                },
            )
            s1_cost = float(s1_headers.get("x-cost-router-estimated-cost-usd", "-1"))
            s1_frontier_calls = frontier_state.call_count()
            if s1_status != 200:
                raise RuntimeError(f"smoke scenario 1 expected HTTP 200, got {s1_status}")
            if s1_headers.get("x-cost-router-escalated") != "false":
                raise RuntimeError("smoke scenario 1 expected X-Cost-Router-Escalated=false")
            if s1_cost != 0.0:
                raise RuntimeError(f"smoke scenario 1 expected $0.00 cost, got {s1_cost}")
            if s1_frontier_calls != 0:
                raise RuntimeError(
                    f"smoke scenario 1 expected 0 frontier calls, got {s1_frontier_calls}"
                )

            # Scenario 2: Tier-1 invalid JSON -> Frontier escalation.
            tier1_state.set_mode("invalid_json")
            s2_status, s2_headers, s2_body = _smoke_post_json(
                main_url,
                {
                    "model": "gpt-4o",
                    "messages": [{"role": "user", "content": "Return JSON with ok=true."}],
                    "response_format": {"type": "json_object"},
                    "max_tokens": 64,
                },
            )
            s2_cost = float(s2_headers.get("x-cost-router-estimated-cost-usd", "-1"))
            s2_frontier_calls = frontier_state.call_count()
            selected_tier2_target = next(
                (
                    t
                    for t in smoke_preset.targets
                    if t.tier == s2_headers.get("x-cost-router-selected-tier")
                ),
                None,
            )
            tier2_is_priced = selected_tier2_target is not None and (
                selected_tier2_target.rates.input > 0.0
                or selected_tier2_target.rates.output > 0.0
            )
            if s2_status != 200:
                raise RuntimeError(f"smoke scenario 2 expected HTTP 200, got {s2_status}")
            if s2_headers.get("x-cost-router-escalated") != "true":
                raise RuntimeError("smoke scenario 2 expected X-Cost-Router-Escalated=true")
            if s2_frontier_calls != 1:
                raise RuntimeError(
                    f"smoke scenario 2 expected 1 frontier call, got {s2_frontier_calls}"
                )
            if tier2_is_priced and s2_cost <= 0.0:
                raise RuntimeError(f"smoke scenario 2 expected cost > 0, got {s2_cost}")
            content_text = s2_body["choices"][0]["message"]["content"]
            if json.loads(content_text).get("ok") is not True:
                raise RuntimeError("smoke scenario 2 expected valid JSON content with ok=true")

            # Scenario 3: Pre-call Budget Gate blocks escalation BEFORE calling Frontier.
            budget_preset = _ensure_priced_escalation_target(smoke_preset, frontier_url)
            tight_service = CostAwareProxyService(
                budget_preset,
                budget_gate=ProxyBudgetGate(max_budget_usd=0.0001, max_request_usd=1.0),
                ledger=ledger,
                transport=None,
                env=smoke_env,
                measured=False,
            )
            tight_proxy = make_proxy_server("127.0.0.1", 0, service=tight_service)
            servers.append((tight_proxy, _start_server_thread(tight_proxy)))
            tight_url = (
                f"http://127.0.0.1:{tight_proxy.server_address[1]}/v1/chat/completions"
            )

            frontier_calls_before = frontier_state.call_count()
            tier1_state.set_mode("http_503")
            s3_status, s3_headers, s3_body = _smoke_post_json(
                tight_url,
                {
                    "model": "auto",
                    "messages": [{"role": "user", "content": "Trigger budget gate check."}],
                    "max_tokens": 512,
                },
            )
            frontier_calls_after = frontier_state.call_count()
            error_obj = s3_body.get("error") if isinstance(s3_body, dict) else {}
            if s3_status != 429:
                raise RuntimeError(f"smoke scenario 3 expected HTTP 429, got {s3_status}")
            if not isinstance(error_obj, dict) or error_obj.get("type") != "budget_exceeded":
                raise RuntimeError(
                    f"smoke scenario 3 expected error.type='budget_exceeded', got {error_obj!r}"
                )
            if frontier_calls_after != frontier_calls_before:
                raise RuntimeError(
                    "smoke scenario 3 leaked a frontier call past the budget gate: "
                    f"{frontier_calls_before} -> {frontier_calls_after}"
                )

            verification = verify_proxy_ledger(active_ledger_path)
            if not verification.ok:
                raise RuntimeError(
                    f"smoke ledger verification failed: {verification.to_dict()}"
                )

            return {
                "ok": True,
                "preset": preset.name,
                "measured": False,
                "scenarios": {
                    "local_tier1_hit": {
                        "http_status": s1_status,
                        "selected_tier": s1_headers.get("x-cost-router-selected-tier"),
                        "selected_model": s1_headers.get("x-cost-router-selected-model"),
                        "escalated": s1_headers.get("x-cost-router-escalated") == "true",
                        "cost_usd": s1_cost,
                        "frontier_calls": s1_frontier_calls,
                    },
                    "tier1_to_frontier_escalation": {
                        "http_status": s2_status,
                        "selected_tier": s2_headers.get("x-cost-router-selected-tier"),
                        "selected_model": s2_headers.get("x-cost-router-selected-model"),
                        "escalated": s2_headers.get("x-cost-router-escalated") == "true",
                        "cost_usd": s2_cost,
                        "frontier_calls": s2_frontier_calls,
                    },
                    "budget_gate_block": {
                        "http_status": s3_status,
                        "error_type": error_obj.get("type"),
                        "error_code": error_obj.get("code"),
                        "frontier_calls_before": frontier_calls_before,
                        "frontier_calls_after": frontier_calls_after,
                        "remaining_budget_usd": s3_headers.get(
                            "x-cost-router-remaining-budget-usd"
                        ),
                    },
                },
                "ledger": verification.to_dict(),
            }
        finally:
            for srv, thread in reversed(servers):
                srv.shutdown()
                srv.server_close()
                thread.join(timeout=2.0)
