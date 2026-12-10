"""AnswerQuestion: the ReAct loop. The model reasons and chooses actions; code rails keep it safe.

Rails: a verdict must be backed by a `get_coverage` result (via the guard); an unknown peril or
unknown policy → abstain; interpretive/conditional → escalate; a token budget + max-steps bound it.
"""

from __future__ import annotations

from dataclasses import dataclass

from policyholder_qa.application.guard import guard
from policyholder_qa.application.ports import LlmPort, PolicyPort, ProposeAnswer, ToolCall, TracePort
from policyholder_qa.domain.models import Answer, CoverageVerdict, PolicyQuestion


@dataclass
class AnswerQuestion:
    llm: LlmPort
    policy: PolicyPort
    trace: TracePort
    token_cap: int = 16_000
    max_steps: int = 8

    def run(self, question: PolicyQuestion) -> Answer:
        policy = self.policy.get_policy(question.policy_id)
        if policy is None:
            self.trace.event("abstain", reason="unknown_policy")
            return Answer(verdict="abstain", escalated=True, reason="unknown policy")

        perils = sorted(policy.perils.keys())
        trajectory: list[CoverageVerdict] = []
        tokens = 0

        for _ in range(self.max_steps):
            action, usage = self.llm.reason(question, list(trajectory), perils)
            tokens += usage.tokens
            self.trace.event("reason", tokens=tokens, action=type(action).__name__)
            if tokens > self.token_cap:
                return Answer(verdict="escalate", escalated=True, reason="token budget reached")

            if isinstance(action, ToolCall):
                verdict = self.policy.get_coverage(question.policy_id, action.peril)
                self.trace.event("tool", peril=action.peril, status=verdict.status)
                if verdict.status in ("unknown_peril", "unknown_policy"):
                    return Answer(verdict="abstain", escalated=True, reason=f"cannot ground peril '{action.peril}'")
                trajectory.append(verdict)
                continue

            if isinstance(action, ProposeAnswer):
                return guard(
                    action,
                    trajectory,
                    in_force=policy.in_force,
                    not_in_force_reason=policy.not_in_force_reason,
                    claim_amount=question.claim_amount,
                )

            # Escalate
            return Answer(verdict="escalate", escalated=True, reason=action.reason)

        return Answer(verdict="escalate", escalated=True, reason="max steps reached")
