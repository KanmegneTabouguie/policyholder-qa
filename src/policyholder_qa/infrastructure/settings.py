"""Environment-driven settings. No secrets in code; sensible offline defaults.

The deterministic core needs nothing here; these drive the live adapters (LiteLLM, Langfuse).
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    token_cap: int = 16_000
    policies_dir: str = "policies"
    litellm_base_url: str | None = None
    litellm_api_key: str | None = None
    litellm_model_tier: str = "tier-premium"  # anthropic/sonnet via the gateway (see AD-0006)
    langfuse_enabled: bool = False


def load_settings() -> Settings:
    return Settings(
        token_cap=int(os.getenv("POLICYHOLDER_TOKEN_CAP", "16000")),
        policies_dir=os.getenv("POLICIES_DIR", "policies"),
        litellm_base_url=os.getenv("LITELLM_BASE_URL") or None,
        litellm_api_key=os.getenv("LITELLM_API_KEY") or None,
        litellm_model_tier=os.getenv("LITELLM_MODEL_TIER", "tier-premium"),
        langfuse_enabled=bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")),
    )
