"""LangGraph orchestrator (infrastructure adapter) for the ReAct answer loop.

This wires the SAME step logic as the plain application loop (``application/answer.py``) into a
LangGraph ``StateGraph``: a Reason node (``LlmPort``) and a CallTool node (``PolicyPort`` +
``get_coverage``), with the deterministic guard rail and the same budget / max-steps bounds. The
core (grounding, guard, abstention) stays framework-free behind ports, so the offline eval runs
without LangGraph; this adapter is runtime orchestration only (AD-0001). ``test_graph.py`` asserts
the graph yields the same ``Answer`` as the plain loop.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from policyholder_qa.application.guard import guard
from policyholder_qa.application.ports import (
    Escalate,
    LlmPort,
    PlannedAction,
    PolicyPort,
    ProposeAnswer,
    ToolCall,
    TracePort,
)
from policyholder_qa.domain.models import Answer, CoverageVerdict, Policy, PolicyQuestion


class AnswerState(TypedDict):
    question: PolicyQuestion
    policy: Policy
    perils: list[str]
    trajectory: list[CoverageVerdict]
    tokens: int
    steps: int
    action: PlannedAction | None
    answer: Answer | None


def _abstain(reason: str) -> Answer:
    return Answer(verdict="abstain", escalated=True, reason=reason)


def _escalate(reason: str) -> Answer:
    return Answer(verdict="escalate", escalated=True, reason=reason)


@dataclass
class LangGraphAnswerer:
    llm: LlmPort
    policy: PolicyPort
    trace: TracePort
    token_cap: int = 16_000
    max_steps: int = 8

    def _reason(self, state: AnswerState) -> dict[str, Any]:
        # Bound the loop exactly like the plain loop: max_steps Reason calls, then escalate.
        if state["steps"] >= self.max_steps:
            return {"answer": _escalate("max steps reached")}
        action, usage = self.llm.reason(state["question"], list(state["trajectory"]), state["perils"])
        tokens = state["tokens"] + usage.tokens
        steps = state["steps"] + 1
        self.trace.event("reason", tokens=tokens, step=steps, action=type(action).__name__)
        if tokens > self.token_cap:
            return {"tokens": tokens, "steps": steps, "answer": _escalate("token budget reached")}
        if isinstance(action, ProposeAnswer):
            policy = state["policy"]
            answer = guard(
                action,
                state["trajectory"],
                in_force=policy.in_force,
                not_in_force_reason=policy.not_in_force_reason,
                claim_amount=state["question"].claim_amount,
            )
            return {"tokens": tokens, "steps": steps, "answer": answer}
        if isinstance(action, Escalate):
            return {"tokens": tokens, "steps": steps, "answer": _escalate(action.reason)}
        return {"tokens": tokens, "steps": steps, "action": action}  # ToolCall

    def _route_reason(self, state: AnswerState) -> str:
        return "end" if state["answer"] is not None else "call"

    def _call_tool(self, state: AnswerState) -> dict[str, Any]:
        action = state["action"]
        assert isinstance(action, ToolCall)  # guaranteed by _route_reason
        verdict = self.policy.get_coverage(state["question"].policy_id, action.peril)
        self.trace.event("tool", peril=action.peril, status=verdict.status)
        if verdict.status in ("unknown_peril", "unknown_policy"):
            return {"answer": _abstain(f"cannot ground peril '{action.peril}'")}
        return {"trajectory": [*state["trajectory"], verdict], "action": None}

    def _route_call(self, state: AnswerState) -> str:
        return "end" if state["answer"] is not None else "reason"

    def _compile(self) -> Any:
        graph = StateGraph(AnswerState)
        graph.add_node("reason", self._reason)
        graph.add_node("call_tool", self._call_tool)
        graph.set_entry_point("reason")
        graph.add_conditional_edges("reason", self._route_reason, {"call": "call_tool", "end": END})
        graph.add_conditional_edges("call_tool", self._route_call, {"reason": "reason", "end": END})
        return graph.compile()

    def run(self, question: PolicyQuestion) -> Answer:
        policy = self.policy.get_policy(question.policy_id)
        if policy is None:
            self.trace.event("abstain", reason="unknown_policy")
            return _abstain("unknown policy")
        identity = getattr(self.llm, "prompt_identity", None)
        if callable(identity):
            self.trace.event("prompt", **identity())
        state: AnswerState = {
            "question": question,
            "policy": policy,
            "perils": sorted(policy.perils.keys()),
            "trajectory": [],
            "tokens": 0,
            "steps": 0,
            "action": None,
            "answer": None,
        }
        final: AnswerState = self._compile().invoke(state, config={"recursion_limit": self.max_steps * 2 + 10})
        answer = final["answer"]
        assert answer is not None  # the graph always terminates with an Answer
        return answer
