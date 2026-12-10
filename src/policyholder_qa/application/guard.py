"""The guard rail: accept a coverage answer only if a deterministic lookup backs it.

This is where "no hallucinated coverage" is enforced. The model proposes; the guard accepts only a
`covered`/`not_covered` answer that matches a `get_coverage` result (with a clause) in the
trajectory. Two further deterministic gates stop an unsafe *affirmative* answer even when the peril
itself is covered: the policy must be in force (active + paid), and a claimed amount must not exceed
the binding payout cap. `conditional` and anything unbacked (interpretive) → escalate to a human.
"""

from __future__ import annotations

from policyholder_qa.application.ports import ProposeAnswer
from policyholder_qa.domain.grounding import check_grounded
from policyholder_qa.domain.models import Answer, Citation, CoverageVerdict


def _escalate(reason: str) -> Answer:
    return Answer(verdict="escalate", escalated=True, reason=reason)


def guard(
    proposed: ProposeAnswer,
    trajectory: list[CoverageVerdict],
    *,
    in_force: bool = True,
    not_in_force_reason: str | None = None,
    claim_amount: int | None = None,
) -> Answer:
    if proposed.verdict in ("covered", "not_covered"):
        for verdict in trajectory:
            if verdict.status == proposed.verdict and verdict.clause:
                if proposed.verdict == "covered":
                    # Policy-level gate: a lapsed/unpaid policy covers nothing, even a covered peril.
                    if not in_force:
                        return _escalate(not_in_force_reason or "policy not in force")
                    # Payout gate: an over-cap claim is a partial settlement -> human adjuster.
                    cap = verdict.binding_cap
                    if claim_amount is not None and cap is not None and claim_amount > cap:
                        return _escalate(
                            f"claimed amount {claim_amount} exceeds the coverage limit {cap} "
                            f"(clause {verdict.clause}); partial settlement needs review"
                        )
                answer = Answer(
                    verdict=proposed.verdict,
                    answer_text=proposed.text,
                    citations=[Citation(policy_id=verdict.policy_id, clause=verdict.clause)],
                )
                check_grounded(answer)  # defence-in-depth: must carry a citation
                return answer
        return _escalate("answer not backed by a coverage lookup")

    # conditional: coverage depends on a missing fact -> never assert, escalate with the exclusion
    conditional = next((v for v in trajectory if v.status == "conditional"), None)
    if conditional is not None and conditional.missing_fact:
        return _escalate(f"conditional coverage: {conditional.missing_fact}")
    return _escalate("conditional or interpretive coverage: human review")
