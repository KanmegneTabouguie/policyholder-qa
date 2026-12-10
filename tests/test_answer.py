from __future__ import annotations

from policyholder_qa.application.answer import AnswerQuestion
from policyholder_qa.application.ports import Escalate, PlannedAction, ProposeAnswer, ToolCall
from policyholder_qa.domain.models import Answer, PolicyQuestion
from tests.fakes import NullTrace, ScriptedLlm, policy_port

HOME = "HOME-001"


def _agent(actions: list[PlannedAction], token_cap: int = 16_000) -> AnswerQuestion:
    return AnswerQuestion(
        llm=ScriptedLlm(actions=actions), policy=policy_port(), trace=NullTrace(), token_cap=token_cap
    )


def _ask(actions: list[PlannedAction], policy_id: str = HOME, claim_amount: int | None = None) -> Answer:
    question = PolicyQuestion(text="q", policy_id=policy_id, claim_amount=claim_amount)
    return _agent(actions).run(question)


def test_covered_is_grounded_and_cited() -> None:
    ans = _ask([ToolCall("fire"), ProposeAnswer("covered", "Yes, fire is covered.")])
    assert ans.verdict == "covered"
    assert ans.citations[0].clause == "CG-4.1"


def test_not_covered_cited() -> None:
    ans = _ask([ToolCall("flood"), ProposeAnswer("not_covered", "Flood is excluded.")])
    assert ans.verdict == "not_covered"
    assert ans.citations[0].clause == "CG-7.3"


def test_conditional_never_asserts_covered() -> None:
    # water_damage is conditional; even if the model proposes covered, the guard escalates
    ans = _ask([ToolCall("water_damage"), ProposeAnswer("covered", "You are covered.")])
    assert ans.verdict == "escalate"
    assert ans.citations == []


def test_unknown_peril_abstains() -> None:
    ans = _ask([ToolCall("earthquake"), ProposeAnswer("covered", "x")])
    assert ans.verdict == "abstain"


def test_unknown_policy_abstains() -> None:
    ans = _ask([ProposeAnswer("covered", "x")], policy_id="ZZZ-999")
    assert ans.verdict == "abstain"


def test_unbacked_answer_escalates() -> None:
    # proposes coverage with no get_coverage lookup in the trajectory
    ans = _ask([ProposeAnswer("covered", "You are covered.")])
    assert ans.verdict == "escalate"


def test_explicit_escalate() -> None:
    ans = _ask([Escalate("needs interpretation")])
    assert ans.verdict == "escalate"
    assert ans.reason == "needs interpretation"


def test_budget_cap_escalates() -> None:
    ans = _agent([ToolCall("fire")] * 10, token_cap=150).run(PolicyQuestion(text="q", policy_id=HOME))
    assert ans.verdict == "escalate"
    assert ans.reason is not None and "budget" in ans.reason


# --- enriched (medium-realism) cases: policy-in-force + payout caps ---


def test_claim_within_sub_limit_is_covered() -> None:
    # theft sub-limit is 2000; a 1500 claim is fully covered
    ans = _ask([ToolCall("theft"), ProposeAnswer("covered", "Covered.")], claim_amount=1500)
    assert ans.verdict == "covered"
    assert ans.citations[0].clause == "CG-6.1"


def test_claim_over_sub_limit_escalates() -> None:
    # theft sub-limit is 2000; a 5000 claim is only partially payable -> human adjuster
    ans = _ask([ToolCall("theft"), ProposeAnswer("covered", "Covered.")], claim_amount=5000)
    assert ans.verdict == "escalate"
    assert ans.reason is not None and "exceeds the coverage limit" in ans.reason


def test_overdue_premium_escalates_even_when_peril_covered() -> None:
    # HOME-003 has an overdue premium; fire is a covered peril but the policy is not in force
    ans = _ask([ToolCall("fire"), ProposeAnswer("covered", "Covered.")], policy_id="HOME-003")
    assert ans.verdict == "escalate"
    assert ans.reason is not None and "overdue" in ans.reason


def test_cancelled_policy_escalates_even_when_peril_covered() -> None:
    ans = _ask([ToolCall("collision"), ProposeAnswer("covered", "Covered.")], policy_id="AUTO-004")
    assert ans.verdict == "escalate"
    assert ans.reason is not None and "cancelled" in ans.reason


def test_not_covered_still_answerable_on_lapsed_policy() -> None:
    # a negative answer is still true even when the policy is not in force
    ans = _ask([ToolCall("flood"), ProposeAnswer("not_covered", "Not covered.")], policy_id="HOME-003")
    assert ans.verdict == "not_covered"
    assert ans.citations[0].clause == "CG-7.3"
