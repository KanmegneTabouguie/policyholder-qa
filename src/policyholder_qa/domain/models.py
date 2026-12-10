"""Pure domain models. No I/O, no LLM, no framework."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# A coverage lookup can only return one of these; the first three come from the policy, the last two
# are "could not ground" signals (unknown peril / unknown policy).
CoverageStatus = Literal["covered", "not_covered", "conditional", "unknown_peril", "unknown_policy"]

# The agent's final verdict to the user.
AnswerVerdict = Literal["covered", "not_covered", "conditional", "abstain", "escalate"]

# Policy-level lifecycle facts. A real insurer's Policy Admin System tracks these, and they gate
# coverage independently of the peril: a lapsed or unpaid policy is not in force.
PolicyStatus = Literal["active", "lapsed", "cancelled"]
PaymentStatus = Literal["paid", "overdue"]


class Citation(BaseModel):
    policy_id: str
    clause: str


class PerilEntry(BaseModel):
    verdict: Literal["covered", "not_covered", "conditional"]
    clause: str
    exclusion: str | None = None
    # Payout structure (EUR). `limit` is the per-occurrence cap for this peril; `sub_limit` is a
    # tighter cap on specific items (e.g. jewellery within theft); `deductible` is the per-peril
    # franchise and falls back to the policy-level deductible when absent.
    limit: int | None = None
    sub_limit: int | None = None
    deductible: int | None = None


class Policy(BaseModel):
    policy_id: str
    product: str
    currency: str = "EUR"
    status: PolicyStatus = "active"
    payment_status: PaymentStatus = "paid"
    deductible: float | None = None
    renewal_date: str | None = None
    perils: dict[str, PerilEntry] = Field(default_factory=dict)

    @property
    def in_force(self) -> bool:
        """A policy only covers anything while active AND paid-up."""
        return self.status == "active" and self.payment_status == "paid"

    @property
    def not_in_force_reason(self) -> str | None:
        if self.status != "active":
            return f"policy {self.policy_id} is {self.status}"
        if self.payment_status == "overdue":
            return f"policy {self.policy_id} has an overdue premium"
        return None


class CoverageVerdict(BaseModel):
    """The deterministic result of `get_coverage` — the authoritative coverage fact."""

    policy_id: str
    peril: str
    status: CoverageStatus
    clause: str | None = None
    missing_fact: str | None = None
    limit: int | None = None
    sub_limit: int | None = None
    deductible: int | None = None

    @property
    def binding_cap(self) -> int | None:
        """The tightest payout cap that applies: the sub-limit if set, otherwise the limit."""
        return self.sub_limit if self.sub_limit is not None else self.limit


class PolicyQuestion(BaseModel):
    text: str
    policy_id: str
    session_id: str | None = None
    # Optional structured amount the holder is claiming for. When present, the guard checks it
    # against the binding cap so an over-limit claim is routed to a human instead of asserted.
    claim_amount: int | None = None


class Answer(BaseModel):
    verdict: AnswerVerdict
    answer_text: str = ""
    citations: list[Citation] = Field(default_factory=list)
    escalated: bool = False
    reason: str | None = None
    agreement: float | None = None
