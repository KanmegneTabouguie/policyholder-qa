from __future__ import annotations

import pytest

from policyholder_qa.domain.grounding import GroundingError, check_grounded
from policyholder_qa.domain.models import Answer, Citation


def test_covered_without_citation_is_rejected() -> None:
    with pytest.raises(GroundingError):
        check_grounded(Answer(verdict="covered"))


def test_covered_with_citation_passes() -> None:
    check_grounded(Answer(verdict="covered", citations=[Citation(policy_id="HOME-001", clause="CG-4.1")]))


def test_abstain_needs_no_citation() -> None:
    check_grounded(Answer(verdict="abstain", escalated=True, reason="unknown policy"))
