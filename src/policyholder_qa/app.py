"""Composition root: wire the live adapters into the orchestrator and answer one question."""

from __future__ import annotations

from policyholder_qa.application.ports import PolicyPort, TracePort
from policyholder_qa.domain.models import Answer, PolicyQuestion
from policyholder_qa.infrastructure.graph import LangGraphAnswerer
from policyholder_qa.infrastructure.langfuse_trace import build_tracer
from policyholder_qa.infrastructure.litellm_llm import LiteLLMReason
from policyholder_qa.infrastructure.policy_fixtures import FixturePolicyPort
from policyholder_qa.infrastructure.settings import Settings, load_settings


def build_answerer(settings: Settings, policy: PolicyPort, trace: TracePort) -> LangGraphAnswerer:
    llm = LiteLLMReason(
        model_tier=settings.litellm_model_tier,
        base_url=settings.litellm_base_url,
        api_key=settings.litellm_api_key,
    )
    return LangGraphAnswerer(llm=llm, policy=policy, trace=trace, token_cap=settings.token_cap)


def answer_question(question: PolicyQuestion, settings: Settings | None = None) -> Answer:
    cfg = settings or load_settings()
    policy = FixturePolicyPort(cfg.policies_dir)
    trace = build_tracer(cfg.langfuse_enabled)
    try:
        return build_answerer(cfg, policy, trace).run(question)
    finally:
        trace.flush()
