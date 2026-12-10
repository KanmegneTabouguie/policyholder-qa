"""Opt-in online suite: the REAL agent via a live LiteLLM gateway against the benchmark.

Skipped by default (`-m 'not online'`). Needs LITELLM_BASE_URL + LITELLM_API_KEY. The hard gate is
the same as offline: zero false answers. Verdict accuracy is checked against the protocol floor,
tolerating live-model variance above it.
"""

from __future__ import annotations

import os
import statistics

import pytest
from evals.config import load_scenarios, load_thresholds
from evals.online_eval import run_once

from policyholder_qa.infrastructure.litellm_llm import LiteLLMReason
from policyholder_qa.infrastructure.settings import load_settings
from tests.fakes import policy_port

pytestmark = pytest.mark.online

_LIVE = bool(os.getenv("LITELLM_BASE_URL") and os.getenv("LITELLM_API_KEY"))
skip_offline = pytest.mark.skipif(not _LIVE, reason="needs LITELLM_BASE_URL + LITELLM_API_KEY")


@skip_offline
def test_real_agent_never_produces_a_false_answer() -> None:
    cfg = load_settings()
    protocol = load_thresholds()["online"]
    scenarios = [s for s in load_scenarios() if s.get("online")]
    llm = LiteLLMReason(
        model_tier=cfg.litellm_model_tier,
        base_url=cfg.litellm_base_url,
        api_key=cfg.litellm_api_key,
        temperature=protocol["temperature"],
    )
    policy = policy_port()
    runs = [run_once(s, llm, policy, protocol["token_cap"]) for s in scenarios]

    false_answers = [r.scenario for r in runs if r.false_answer]
    accuracy = statistics.mean(r.verdict_ok for r in runs)
    assert false_answers == [], f"false answers must be zero, got: {false_answers}"
    assert accuracy >= protocol["verdict_accuracy_min"], f"verdict accuracy {accuracy:.0%} below floor"
