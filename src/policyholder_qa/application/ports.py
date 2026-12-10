"""Ports + the actions the Reason node can take. Adapters implement the ports at the edge."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

from policyholder_qa.domain.models import CoverageVerdict, Policy, PolicyQuestion


@dataclass(frozen=True)
class ToolCall:
    """Call get_coverage for a peril (the only tool the MVP loop needs)."""

    peril: str


@dataclass(frozen=True)
class ProposeAnswer:
    verdict: Literal["covered", "not_covered", "conditional"]
    text: str


@dataclass(frozen=True)
class Escalate:
    reason: str


# What the model decides to do next.
PlannedAction = ToolCall | ProposeAnswer | Escalate


@dataclass(frozen=True)
class LlmUsage:
    tokens: int


class LlmPort(Protocol):
    def reason(
        self, question: PolicyQuestion, trajectory: list[CoverageVerdict], perils: list[str]
    ) -> tuple[PlannedAction, LlmUsage]: ...


class PolicyPort(Protocol):
    def get_policy(self, policy_id: str) -> Policy | None: ...

    def get_coverage(self, policy_id: str, peril: str) -> CoverageVerdict: ...


class TracePort(Protocol):
    def event(self, name: str, **attrs: object) -> None: ...
