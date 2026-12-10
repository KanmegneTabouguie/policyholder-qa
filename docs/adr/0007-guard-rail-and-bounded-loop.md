# AD-0007 — Guard rail + bounded loop + in-force & payout gates

- **Status:** Accepted (2026-12-10)
- **Relates to:** AD-0002 (deterministic grounding), AD-0008 (abstain/escalate)

## Context

The model proposes; something deterministic must decide whether a proposal is safe to return, and
the loop must not run unbounded.

## Decision

A **guard** (`application/guard.py`) accepts an affirmative answer only if it is backed by a
`get_coverage` result with a clause, and applies two further deterministic gates on an *affirmative*
answer:

1. **Policy in force** — `status == active` AND `payment_status == paid`; a lapsed/unpaid policy
   covers nothing, so a covered peril still escalates.
2. **Binding payout cap** — a `claim_amount` above `sub_limit` (else `limit`) is a partial
   settlement and escalates to a human adjuster.

`conditional`/interpretive always escalates. The loop is bounded by a **token budget** and a
**max-steps** cap; hitting either escalates.

## Why

- "Covered" is never a property of the peril alone: it is peril x policy-in-force x payout cap. Each
  gate runs on structured facts, never on the model's judgement.
- Bounds make cost and latency predictable and prevent loops.

## Consequences

- (+) The safety property holds regardless of what the model proposes.
- (+) New escalation paths (lapsed, over-cap) are tested deterministically.
- (-) The agent escalates more often; this is the intended bias for an insurance assistant.

## Alternatives considered

1. **Trust the model to apply limits/status.** Rejected: these are the exact facts a model gets
   subtly wrong, and the cost of error is a mis-statement of coverage.
2. **No max-steps, rely on the budget only.** Rejected: step cap is a cheaper, clearer bound.
