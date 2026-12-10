"""Offline test doubles: a scripted Reason model and a null tracer. The PolicyPort used in tests is
the REAL fixture adapter (deterministic), so the eval exercises the real coverage path."""

from __future__ import annotations

import pathlib
from dataclasses import dataclass

from policyholder_qa.application.ports import Escalate, LlmUsage, PlannedAction
from policyholder_qa.domain.models import CoverageVerdict, PolicyQuestion
from policyholder_qa.infrastructure.policy_fixtures import FixturePolicyPort

POLICIES_DIR = pathlib.Path(__file__).resolve().parent.parent / "policies"


def policy_port() -> FixturePolicyPort:
    return FixturePolicyPort(POLICIES_DIR)


class NullTrace:
    def event(self, name: str, **attrs: object) -> None:
        return None


@dataclass
class ScriptedLlm:
    """Plays a fixed list of actions (the agent's decisions), then escalates."""

    actions: list[PlannedAction]
    tokens_per_step: int = 100
    _index: int = 0

    def reason(
        self, question: PolicyQuestion, trajectory: list[CoverageVerdict], perils: list[str]
    ) -> tuple[PlannedAction, LlmUsage]:
        if self._index < len(self.actions):
            action = self.actions[self._index]
            self._index += 1
        else:
            action = Escalate("no more scripted actions")
        return action, LlmUsage(tokens=self.tokens_per_step)
