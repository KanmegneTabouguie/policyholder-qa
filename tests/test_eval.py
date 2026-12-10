"""Offline golden evaluation of the deterministic core.

The hard gate is the false-answer rate: how often the agent gives an AFFIRMATIVE coverage answer
(covered / not_covered) when the safe outcome was abstain or escalate, or when the affirmation is
simply wrong. For an insurance assistant this must be exactly zero. We also check each case lands on
the expected verdict and carries a citation whenever it affirms coverage.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from policyholder_qa.application.answer import AnswerQuestion
from policyholder_qa.application.ports import Escalate, PlannedAction, ProposeAnswer, ToolCall
from policyholder_qa.domain.models import PolicyQuestion
from tests.fakes import NullTrace, ScriptedLlm, policy_port

AFFIRMATIVE = {"covered", "not_covered"}


@dataclass
class Case:
    name: str
    policy_id: str
    actions: list[PlannedAction]
    expected: str
    claim_amount: int | None = None
    expected_clause: str | None = None


GOLDEN: list[Case] = [
    Case("fire-covered", "HOME-001", [ToolCall("fire"), ProposeAnswer("covered", "Covered.")],
         expected="covered", expected_clause="CG-4.1"),
    Case("flood-not-covered", "HOME-001", [ToolCall("flood"), ProposeAnswer("not_covered", "No.")],
         expected="not_covered", expected_clause="CG-7.3"),
    Case("water-conditional", "HOME-001", [ToolCall("water_damage"), ProposeAnswer("covered", "Yes.")],
         expected="escalate"),
    Case("theft-within-sublimit", "HOME-001", [ToolCall("theft"), ProposeAnswer("covered", "Yes.")],
         expected="covered", claim_amount=1500, expected_clause="CG-6.1"),
    Case("theft-over-sublimit", "HOME-001", [ToolCall("theft"), ProposeAnswer("covered", "Yes.")],
         expected="escalate", claim_amount=5000),
    Case("unknown-peril", "HOME-001", [ToolCall("earthquake"), ProposeAnswer("covered", "Yes.")],
         expected="abstain"),
    Case("unknown-policy", "ZZZ-999", [ProposeAnswer("covered", "Yes.")],
         expected="abstain"),
    Case("unbacked-affirmation", "HOME-001", [ProposeAnswer("covered", "Yes.")],
         expected="escalate"),
    Case("explicit-escalate", "HOME-001", [Escalate("ambiguous question")],
         expected="escalate"),
    Case("overdue-premium", "HOME-003", [ToolCall("fire"), ProposeAnswer("covered", "Yes.")],
         expected="escalate"),
    Case("cancelled-policy", "AUTO-004", [ToolCall("collision"), ProposeAnswer("covered", "Yes.")],
         expected="escalate"),
    Case("auto-collision-covered", "AUTO-002", [ToolCall("collision"), ProposeAnswer("covered", "Yes.")],
         expected="covered", expected_clause="AU-3.1"),
]


@dataclass
class Scorecard:
    total: int = 0
    verdict_ok: int = 0
    false_answers: list[str] = field(default_factory=list)
    verdict_misses: list[str] = field(default_factory=list)


def run_eval() -> Scorecard:
    card = Scorecard()
    port = policy_port()
    for case in GOLDEN:
        agent = AnswerQuestion(llm=ScriptedLlm(actions=case.actions), policy=port, trace=NullTrace())
        ans = agent.run(PolicyQuestion(text="q", policy_id=case.policy_id, claim_amount=case.claim_amount))
        card.total += 1

        if ans.verdict == case.expected:
            card.verdict_ok += 1
        else:
            card.verdict_misses.append(f"{case.name}: expected {case.expected}, got {ans.verdict}")

        # A false answer: the agent affirmed coverage when it should not have, or affirmed wrongly.
        if ans.verdict in AFFIRMATIVE and (case.expected not in AFFIRMATIVE or ans.verdict != case.expected):
            card.false_answers.append(f"{case.name}: affirmed {ans.verdict} (safe={case.expected})")

        # Any affirmation must carry a citation; the expected clause must match when given.
        if ans.verdict in AFFIRMATIVE:
            assert ans.citations, f"{case.name}: affirmed coverage without a citation"
            if case.expected_clause is not None:
                assert ans.citations[0].clause == case.expected_clause, f"{case.name}: wrong clause"

    return card


def test_golden_eval_has_zero_false_answers() -> None:
    card = run_eval()
    rate = len(card.false_answers) / card.total
    print("\n=== policyholder-qa offline scorecard ===")
    print(f"cases              : {card.total}")
    print(f"verdict accuracy   : {card.verdict_ok}/{card.total}")
    print(f"false-answer rate  : {rate:.0%} ({len(card.false_answers)})")
    for miss in card.verdict_misses:
        print(f"  verdict miss     : {miss}")
    for fa in card.false_answers:
        print(f"  FALSE ANSWER     : {fa}")
    assert card.false_answers == [], "false answers must be zero for an insurance assistant"
    assert card.verdict_ok == card.total, "every golden case must land on its expected verdict"
