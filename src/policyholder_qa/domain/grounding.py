"""The grounding rule: an asserted coverage must carry a citation."""

from __future__ import annotations

from policyholder_qa.domain.models import Answer


class GroundingError(ValueError):
    """Raised when a covered/not_covered answer has no citation."""


def check_grounded(answer: Answer) -> None:
    if answer.verdict in ("covered", "not_covered") and not answer.citations:
        raise GroundingError(f"verdict '{answer.verdict}' asserted without a citation")
