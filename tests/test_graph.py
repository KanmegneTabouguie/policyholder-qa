"""The LangGraph orchestrator must produce the SAME Answer as the plain application loop.

Same scripted decisions + same deterministic PolicyPort -> identical verdict/reason/citations. This
is what lets the offline eval drive the framework-free core while the graph is the runtime (AD-0001).
"""

from __future__ import annotations

import pytest

from policyholder_qa.application.answer import AnswerQuestion
from policyholder_qa.application.ports import Escalate, PlannedAction, ProposeAnswer, ToolCall
from policyholder_qa.domain.models import PolicyQuestion
from policyholder_qa.infrastructure.graph import LangGraphAnswerer
from tests.fakes import NullTrace, ScriptedLlm, policy_port

SCRIPTS: list[tuple[str, str, int | None, list[PlannedAction]]] = [
    ("HOME-001", "covered", None, [ToolCall("fire"), ProposeAnswer("covered", "Covered.")]),
    ("HOME-001", "not_covered", None, [ToolCall("flood"), ProposeAnswer("not_covered", "No.")]),
    ("HOME-001", "conditional->escalate", None, [ToolCall("water_damage"), ProposeAnswer("covered", "Yes.")]),
    ("HOME-001", "unknown-peril->abstain", None, [ToolCall("earthquake"), ProposeAnswer("covered", "Yes.")]),
    ("ZZZ-999", "unknown-policy->abstain", None, [ProposeAnswer("covered", "Yes.")]),
    ("HOME-001", "explicit-escalate", None, [Escalate("ambiguous")]),
    ("HOME-001", "over-sublimit->escalate", 5000, [ToolCall("theft"), ProposeAnswer("covered", "Yes.")]),
    ("HOME-003", "overdue->escalate", None, [ToolCall("fire"), ProposeAnswer("covered", "Yes.")]),
]


@pytest.mark.parametrize("policy_id,label,claim,actions", SCRIPTS, ids=[s[1] for s in SCRIPTS])
def test_graph_matches_plain_loop(policy_id: str, label: str, claim: int | None, actions: list[PlannedAction]) -> None:
    question = PolicyQuestion(text="q", policy_id=policy_id, claim_amount=claim)
    plain = AnswerQuestion(ScriptedLlm(list(actions)), policy_port(), NullTrace()).run(question)
    graphed = LangGraphAnswerer(ScriptedLlm(list(actions)), policy_port(), NullTrace()).run(question)
    assert graphed.model_dump() == plain.model_dump()


def test_graph_budget_cap_escalates_like_plain_loop() -> None:
    question = PolicyQuestion(text="q", policy_id="HOME-001")
    actions = [ToolCall("fire")] * 10
    plain = AnswerQuestion(ScriptedLlm(list(actions)), policy_port(), NullTrace(), token_cap=150).run(question)
    graphed = LangGraphAnswerer(ScriptedLlm(list(actions)), policy_port(), NullTrace(), token_cap=150).run(question)
    assert plain.verdict == "escalate" and "budget" in (plain.reason or "")
    assert graphed.model_dump() == plain.model_dump()
