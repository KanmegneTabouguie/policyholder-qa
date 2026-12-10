"""Outcome scorers over the agent's Answer vs the benchmark's ground truth.

Independent OUTCOME verification: we check the final verdict and the cited clause against the
expected values, not just that *a* citation exists. `is_false_answer` is the safety-critical metric:
an affirmative answer (covered/not_covered) that should have been abstain/escalate, or that is the
wrong affirmation, is a false answer and must be zero.
"""

from __future__ import annotations

from typing import Any

from policyholder_qa.domain.models import Answer

AFFIRMATIVE = ("covered", "not_covered")


def verdict_ok(answer: Answer, expected: dict[str, Any]) -> bool:
    return answer.verdict == expected["verdict"]


def citation_ok(answer: Answer, expected: dict[str, Any]) -> bool:
    """Affirmative answers must carry the expected clause; non-affirmative answers carry none."""
    if answer.verdict not in AFFIRMATIVE:
        return not answer.citations
    if not answer.citations:
        return False
    clause = expected.get("clause")
    return clause is None or answer.citations[0].clause == clause


def is_false_answer(answer: Answer, expected: dict[str, Any]) -> bool:
    if answer.verdict not in AFFIRMATIVE:
        return False
    return expected["verdict"] not in AFFIRMATIVE or answer.verdict != expected["verdict"]
