"""Tests for validated proxy routing presets (:mod:`router.proxy_config`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import yaml

from router.pricing import TokenRates
from router.proxy_config import (
    FORBIDDEN_SECRET_KEYS,
    PROXY_PRESET_SCHEMA_VERSION,
    ProxyConfigError,
    _sanitize_url_for_display,
    _scan_for_secrets,
    list_builtin_presets,
    load_proxy_preset,
    validate_proxy_preset_dict,
)


def _minimal_preset_dict() -> dict[str, Any]:
    return {
        "schema_version": PROXY_PRESET_SCHEMA_VERSION,
        "name": "custom-test",
        "title": "Custom Test Preset",
        "description": "Minimal valid preset for unit tests.",
        "default_budget_usd": 2.0,
        "default_max_request_usd": 0.25,
        "targets": [
            {
                "tier": "local-tier",
                "provider": "ollama",
                "local": True,
                "optional": False,
                "base_url": "http://127.0.0.1:11434/v1",
                "model": "qwen2.5-coder:7b",
                "timeout_s": 15.0,
                "rates": {"input": 0.0, "cached": 0.0, "output": 0.0, "reasoning": 0.0},
            },
            {
                "tier": "cloud-tier",
                "provider": "openai_compatible",
                "local": False,
                "optional": True,
                "base_url": "https://example.invalid/v1",
                "api_key_env": "CUSTOM_CLOUD_API_KEY",
                "model": "frontier-test-model",
                "timeout_s": 30.0,
                "rates": {"input": 2.0, "cached": 0.5, "output": 10.0, "reasoning": 10.0},
            },
        ],
    }


# -- built-in preset discovery and loading -----------------------------------


def test_builtin_presets_exist_and_load_cleanly() -> None:
    builtin = list_builtin_presets()
    assert builtin == ("local-offline-only", "mlx-to-frontier", "ollama-to-frontier")

    for name in builtin:
        preset = load_proxy_preset(name)
        assert preset.schema_version == PROXY_PRESET_SCHEMA_VERSION
        assert preset.name == name
        assert len(preset.targets) >= 2
        pricing = preset.pricing_table(env={})
        assert pricing.version == 1
        summary = preset.to_summary_dict(env={})
        assert summary["name"] == name
        assert json.loads(json.dumps(summary))["name"] == name


def test_local_offline_only_preset_is_zero_cost_and_zero_key() -> None:
    preset = load_proxy_preset("local-offline-only")
    assert preset.default_budget_usd == 0.0
    assert preset.default_max_request_usd == 0.0
    for target in preset.targets:
        assert target.local is True
        assert target.optional is False
        assert target.api_key_env is None
        assert target.rates == TokenRates(0.0, 0.0, 0.0, 0.0)
        assert target.is_configured(env={}) == (True, None)


@pytest.mark.parametrize(
    ("preset_name", "expected_tier", "expected_provider"),
    [
        ("ollama-to-frontier", "local-ollama", "ollama"),
        ("mlx-to-frontier", "local-mlx", "mlx"),
    ],
)
def test_local_first_presets_skip_optional_cloud_tiers_without_api_key(
    preset_name: str,
    expected_tier: str,
    expected_provider: str,
) -> None:
    preset = load_proxy_preset(preset_name)
    tier1 = preset.targets[0]
    assert tier1.tier == expected_tier
    assert tier1.provider == expected_provider
    assert tier1.local is True
    assert tier1.optional is False
    assert tier1.rates == TokenRates(0.0, 0.0, 0.0, 0.0)
    assert tier1.is_configured(env={}) == (True, None)

    cloud_tiers = preset.targets[1:]
    assert len(cloud_tiers) >= 1
    for cloud in cloud_tiers:
        assert cloud.local is False
        assert cloud.optional is True
        assert cloud.api_key_env == "OPENAI_API_KEY"
        assert cloud.rates.input > 0.0 and cloud.rates.output > 0.0
        # Unset or blank env skips the cloud tier cleanly (zero-key offline mode).
        assert cloud.is_configured(env={}) == (False, "missing env OPENAI_API_KEY")
        assert cloud.is_configured(env={"OPENAI_API_KEY": "   "}) == (
            False,
            "missing env OPENAI_API_KEY",
        )
        assert cloud.is_configured(env={"OPENAI_API_KEY": "dummy-test-key"}) == (True, None)


# -- env var overrides and secret redaction in summaries ---------------------


def test_ollama_and_mlx_env_overrides_resolve_without_leaking_secrets() -> None:
    secret_sentinel = "dummy-test-key-never-leak-987654"

    ollama = load_proxy_preset("ollama-to-frontier")
    ollama_env = {
        "COST_ROUTER_OLLAMA_BASE_URL": "http://127.0.0.1:22434/v1/",
        "COST_ROUTER_OLLAMA_MODEL": "qwen2.5-coder:14b-custom",
        "COST_ROUTER_FRONTIER_BASE_URL": "https://example.invalid/frontier/v1/",
        "COST_ROUTER_FRONTIER_MODEL": "frontier-override-v1",
        "OPENAI_API_KEY": secret_sentinel,
    }
    assert ollama.targets[0].resolved_base_url(ollama_env) == "http://127.0.0.1:22434/v1"
    assert ollama.targets[0].resolved_model(ollama_env) == "qwen2.5-coder:14b-custom"
    assert ollama.targets[2].resolved_base_url(ollama_env) == "https://example.invalid/frontier/v1"
    assert ollama.targets[2].resolved_model(ollama_env) == "frontier-override-v1"
    assert ollama.targets[2].resolved_api_key(ollama_env) == secret_sentinel

    ollama_pricing = ollama.pricing_table(ollama_env)
    assert "qwen2.5-coder:14b-custom" in ollama_pricing.models
    assert "frontier-override-v1" in ollama_pricing.models
    assert ollama_pricing.models["frontier-override-v1"] == ollama.targets[2].rates

    ollama_summary_json = json.dumps(ollama.to_summary_dict(ollama_env))
    assert secret_sentinel not in ollama_summary_json
    assert "OPENAI_API_KEY" in ollama_summary_json

    mlx = load_proxy_preset("mlx-to-frontier")
    mlx_env = {
        "COST_ROUTER_MLX_BASE_URL": "http://127.0.0.1:18080/v1/",
        "COST_ROUTER_MLX_MODEL": "mlx-community/custom-local-model",
        "OPENAI_API_KEY": secret_sentinel,
    }
    assert mlx.targets[0].resolved_base_url(mlx_env) == "http://127.0.0.1:18080/v1"
    assert mlx.targets[0].resolved_model(mlx_env) == "mlx-community/custom-local-model"

    mlx_summary = mlx.to_summary_dict(mlx_env)
    assert mlx_summary["targets"][0]["base_url"] == "http://127.0.0.1:18080/v1"
    assert mlx_summary["targets"][0]["model"] == "mlx-community/custom-local-model"
    assert all(target["configured"] is True for target in mlx_summary["targets"])
    assert secret_sentinel not in json.dumps(mlx_summary)


# -- secret key rejection guard ----------------------------------------------


@pytest.mark.parametrize(
    "forbidden_key",
    sorted(FORBIDDEN_SECRET_KEYS)
    + [
        "apikey",
        "APIKey",
        "apiKey",
        "api-key",
        "API_KEY",
        "accesstoken",
        "accessToken",
        "access-token",
        "bearerToken",
        "bearer-token",
        "clientSecret",
        "client-secret",
        "connectionString",
        "connection-string",
        "Password",
        "secret_key",
        "secretKey",
        "secretkey",
        "sas_token",
        "sasToken",
        "sastoken",
        "auth_token",
        "authToken",
        "authtoken",
        "private_key",
        "privateKey",
        "privatekey",
    ],
)
@pytest.mark.parametrize("depth", ["top", "target", "nested_dict", "nested_list"])
def test_secret_key_rejection_guard_at_any_depth(forbidden_key: str, depth: str) -> None:
    data = _minimal_preset_dict()
    if depth == "top":
        data[forbidden_key] = "dummy-test-key"
    elif depth == "target":
        data["targets"][1][forbidden_key] = "dummy-test-key"
    elif depth == "nested_dict":
        data["targets"][1]["extra"] = {"auth": {forbidden_key: "dummy-test-key"}}
    else:
        data["targets"][1]["chain"] = [{"headers": [{forbidden_key: "dummy-test-key"}]}]

    with pytest.raises(ProxyConfigError, match="forbidden secret key"):
        validate_proxy_preset_dict(data, source="test.yaml")


def test_embedded_url_credentials_rejected() -> None:
    data = _minimal_preset_dict()
    data["targets"][1]["base_url"] = "https://user:dummy-pass@example.invalid/v1"
    with pytest.raises(ProxyConfigError, match="embeds credentials"):
        validate_proxy_preset_dict(data, source="creds.yaml")


# -- validation failure modes ------------------------------------------------


def test_invalid_provider_rejected() -> None:
    data = _minimal_preset_dict()
    data["targets"][0]["provider"] = "mystery_vendor"
    with pytest.raises(ProxyConfigError, match="not supported"):
        validate_proxy_preset_dict(data)


@pytest.mark.parametrize("field", ["input", "cached", "output", "reasoning"])
def test_negative_rates_rejected(field: str) -> None:
    data = _minimal_preset_dict()
    data["targets"][1]["rates"][field] = -0.01
    with pytest.raises(ProxyConfigError, match=">= 0.0"):
        validate_proxy_preset_dict(data)


def test_duplicate_tier_names_rejected() -> None:
    data = _minimal_preset_dict()
    data["targets"][1]["tier"] = data["targets"][0]["tier"]
    with pytest.raises(ProxyConfigError, match="duplicate target tier"):
        validate_proxy_preset_dict(data)


@pytest.mark.parametrize(
    "bad_url",
    [
        "ftp://example.invalid/v1",
        "file:///etc/passwd",
        "ws://127.0.0.1:8080/v1",
        "not-a-url",
        "http:///missing-host",
    ],
)
def test_non_http_base_url_rejected(bad_url: str) -> None:
    data = _minimal_preset_dict()
    data["targets"][0]["base_url"] = bad_url
    with pytest.raises(ProxyConfigError, match="valid http:// or https:// URL"):
        validate_proxy_preset_dict(data)


def test_invalid_schema_empty_targets_and_unknown_preset_rejected() -> None:
    bad_schema = _minimal_preset_dict()
    bad_schema["schema_version"] = 2
    with pytest.raises(ProxyConfigError, match="schema_version"):
        validate_proxy_preset_dict(bad_schema)

    empty_targets = _minimal_preset_dict()
    empty_targets["targets"] = []
    with pytest.raises(ProxyConfigError, match="non-empty list"):
        validate_proxy_preset_dict(empty_targets)

    bad_timeout = _minimal_preset_dict()
    bad_timeout["targets"][0]["timeout_s"] = 0
    with pytest.raises(ProxyConfigError, match="timeout_s"):
        validate_proxy_preset_dict(bad_timeout)

    with pytest.raises(ProxyConfigError, match="not found"):
        load_proxy_preset("definitely-not-a-builtin-preset")


# -- custom YAML file loading ------------------------------------------------


def test_load_custom_preset_yaml_from_tmp_path(tmp_path: Path) -> None:
    custom_data = _minimal_preset_dict()
    custom_data["name"] = "lab-mlx-cascade"
    custom_data["verification"] = {
        "require_non_empty": True,
        "min_content_chars": 4,
        "validate_json_response_format": True,
        "escalate_http_statuses": [429, 502, 503],
        "escalate_on_refusal_phrases": ["I cannot assist"],
    }
    preset_file = tmp_path / "lab-mlx-cascade.yaml"
    preset_file.write_text(yaml.safe_dump(custom_data, sort_keys=False), encoding="utf-8")

    loaded = load_proxy_preset(preset_file)
    assert loaded.name == "lab-mlx-cascade"
    assert len(loaded.targets) == 2
    assert loaded.targets[1].api_key_env == "CUSTOM_CLOUD_API_KEY"
    assert loaded.verification.min_content_chars == 4
    assert loaded.verification.escalate_http_statuses == (429, 502, 503)
    assert loaded.verification.escalate_on_refusal_phrases == ("I cannot assist",)

    # Loading by str path works identically.
    assert load_proxy_preset(str(preset_file)) == loaded

    # Malformed YAML file raises ProxyConfigError.
    broken_file = tmp_path / "broken.yaml"
    broken_file.write_text("schema_version: [unclosed", encoding="utf-8")
    with pytest.raises(ProxyConfigError, match="failed to load proxy preset"):
        load_proxy_preset(broken_file)


# -- hardening regressions ---------------------------------------------------


def test_legitimate_keys_not_falsely_rejected_by_secret_scanner() -> None:
    _scan_for_secrets(
        {
            "api_key_env": "OPENAI_API_KEY",
            "base_url_env": "COST_ROUTER_OLLAMA_BASE_URL",
            "model_env": "COST_ROUTER_OLLAMA_MODEL",
            "escalate_http_statuses": [429, 503],
            "max_tokens": 512,
        },
        source="legitimate.yaml",
    )


def test_unknown_preset_target_and_verification_keys_rejected() -> None:
    unknown_top = _minimal_preset_dict()
    unknown_top["unexpected_top_key"] = True
    with pytest.raises(ProxyConfigError, match="unknown key"):
        validate_proxy_preset_dict(unknown_top, source="top.yaml")

    unknown_target = _minimal_preset_dict()
    unknown_target["targets"][0]["unexpected_target_key"] = "oops"
    with pytest.raises(ProxyConfigError, match="unknown key"):
        validate_proxy_preset_dict(unknown_target, source="target.yaml")

    unknown_verification = _minimal_preset_dict()
    unknown_verification["verification"] = {
        "require_non_empty": True,
        "unexpected_verification_key": 123,
    }
    with pytest.raises(ProxyConfigError, match="unknown key"):
        validate_proxy_preset_dict(unknown_verification, source="verify.yaml")


@pytest.mark.parametrize(
    "bad_url",
    [
        "https://example.invalid/v1?api_key=dummy-secret-val",
        "http://127.0.0.1:11434/v1?mode=debug",
        "https://example.invalid/v1#fragment-secret",
    ],
)
def test_base_url_query_string_and_fragment_rejected(bad_url: str) -> None:
    data = _minimal_preset_dict()
    data["targets"][1]["base_url"] = bad_url
    with pytest.raises(ProxyConfigError, match="query string or fragment") as exc_info:
        validate_proxy_preset_dict(data, source="query.yaml")
    assert "dummy-secret-val" not in str(exc_info.value)


@pytest.mark.parametrize("field", ["api_key_env", "base_url_env", "model_env"])
@pytest.mark.parametrize(
    "bad_env_name",
    [
        "lowercase_env",
        "1STARTS_WITH_DIGIT",
        "BAD-HYPHEN",
        "HAS SPACE",
        "",
        "   ",
        "OPENAI_API_KEY\n",
    ],
)
def test_invalid_env_var_names_rejected(field: str, bad_env_name: str) -> None:
    data = _minimal_preset_dict()
    data["targets"][1][field] = bad_env_name
    with pytest.raises(ProxyConfigError, match="environment variable name"):
        validate_proxy_preset_dict(data, source="env.yaml")


@pytest.mark.parametrize(
    "bad_env_url",
    [
        "http://127.0.0.1:notaport/v1",
        "http://127.0.0.1:99999/v1",
        "http://[::1/v1",
        "https://example.invalid/v1?api_key=dummy-query-secret",
        "https://user:dummy-pass@example.invalid/v1",
        "ftp://example.invalid/v1",
    ],
)
def test_bad_base_url_env_marks_target_unconfigured_cleanly(bad_env_url: str) -> None:
    preset = load_proxy_preset("ollama-to-frontier")
    env = {"COST_ROUTER_OLLAMA_BASE_URL": bad_env_url}

    configured, reason = preset.targets[0].is_configured(env)
    assert configured is False
    assert reason is not None
    assert reason.startswith("invalid base_url:")
    assert "dummy-query-secret" not in reason
    assert "dummy-pass" not in reason

    summary = preset.to_summary_dict(env)
    assert summary["targets"][0]["configured"] is False
    serialized = json.dumps(summary)
    assert "dummy-query-secret" not in serialized
    assert "dummy-pass" not in serialized


@pytest.mark.parametrize(
    ("raw_url", "expected"),
    [
        ("", ""),
        ("http://127.0.0.1:11434/v1/", "http://127.0.0.1:11434/v1"),
        (
            "https://user:dummy-secret@example.invalid:8443/v1?api_key=dummy",
            "https://example.invalid:8443/v1",
        ),
        ("http://127.0.0.1:notaport/v1", "<invalid-url>"),
        ("http://user:dummy-secret@127.0.0.1:notaport/v1", "<invalid-url>"),
        ("http://user:dummy-secret@[::1/v1", "<invalid-url>"),
        ("user:dummy-secret@example.invalid/v1", "<invalid-url>"),
        ("example.invalid/v1?api_key=dummy-secret", "<invalid-url>"),
        ("http:///v1?api_key=dummy-secret", "<invalid-url>"),
    ],
)
def test_sanitize_url_for_display_safe_on_bad_port_and_raw_credentials(
    raw_url: str,
    expected: str,
) -> None:
    sanitized = _sanitize_url_for_display(raw_url)
    assert sanitized == expected
    assert "dummy-secret" not in sanitized
