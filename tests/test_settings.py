from __future__ import annotations

import pytest

from policyholder_qa.infrastructure.settings import load_settings


def test_defaults_are_offline_and_premium(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("LITELLM_BASE_URL", "LITELLM_API_KEY", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY"):
        monkeypatch.delenv(var, raising=False)
    cfg = load_settings()
    assert cfg.litellm_model_tier == "tier-premium"  # anthropic/sonnet via the gateway
    assert cfg.litellm_base_url is None
    assert cfg.langfuse_enabled is False


def test_langfuse_enabled_only_with_both_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk")
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    assert load_settings().langfuse_enabled is False
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk")
    assert load_settings().langfuse_enabled is True


def test_token_cap_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POLICYHOLDER_TOKEN_CAP", "999")
    assert load_settings().token_cap == 999
