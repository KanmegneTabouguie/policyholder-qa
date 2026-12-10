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


def accepted_verdicts(expected: dict[str, Any]) -> list[str]:
    """The safe-correct verdicts for a scenario. Usually one; some questions have several equally
    safe non-answers (e.g. an out-of-policy peril may abstain OR escalate), listed in `accept`."""
    accept = expected.get("accept")
    return list(accept) if accept else [expected["verdict"]]


def verdict_ok(answer: Answer, expected: dict[str, Any]) -> bool:
    return answer.verdict in accepted_verdicts(expected)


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
