"""PolicyPort over structured fixtures — a stand-in for the insurer's Policy Admin System.

`get_coverage` is deterministic: it reads the policy record and validates the peril against the
policy's closed set (unknown peril / unknown policy are explicit statuses, never a guess).
"""

from __future__ import annotations

import pathlib

from policyholder_qa.domain.models import CoverageVerdict, Policy


class FixturePolicyPort:
    def __init__(self, directory: str | pathlib.Path = "policies") -> None:
        self._dir = pathlib.Path(directory)

    def get_policy(self, policy_id: str) -> Policy | None:
        path = self._dir / f"{policy_id}.json"
        if not path.exists():
            return None
        return Policy.model_validate_json(path.read_text(encoding="utf-8"))

    def get_coverage(self, policy_id: str, peril: str) -> CoverageVerdict:
        policy = self.get_policy(policy_id)
        if policy is None:
            return CoverageVerdict(policy_id=policy_id, peril=peril, status="unknown_policy")
        entry = policy.perils.get(peril)
        if entry is None:
            return CoverageVerdict(policy_id=policy_id, peril=peril, status="unknown_peril")
        policy_deductible = int(policy.deductible) if policy.deductible is not None else None
        return CoverageVerdict(
            policy_id=policy_id,
            peril=peril,
            status=entry.verdict,
            clause=entry.clause,
            missing_fact=entry.exclusion,
            limit=entry.limit,
            sub_limit=entry.sub_limit,
            deductible=entry.deductible if entry.deductible is not None else policy_deductible,
        )
