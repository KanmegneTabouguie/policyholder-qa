# AD-0008 — Abstain/escalate over answering; false-answer rate = 0 hard gate

- **Status:** Accepted (2026-12-10)
- **Relates to:** AD-0002 (deterministic grounding), AD-0007 (guard)

## Context

For an insurance assistant, a confident wrong answer is worse than no answer. The eval must measure
the thing that matters, not just coverage or latency.

## Decision

The agent is biased to **abstain** (cannot ground: unknown policy/peril) or **escalate**
(interpretive, conditional, not-in-force, over-cap) rather than answer. The headline eval metric is
the **false-answer rate** — an affirmative answer (covered/not_covered) that should have been
abstain/escalate, or that is the wrong affirmation — and its threshold is **0**, enforced offline in
CI (`tests/test_eval.py`) and asserted again by the online suite.

## Why

- The dangerous failure is a false affirmation, so it gets its own metric and a zero threshold.
- Verdict accuracy and citation-correctness are measured too, but never at the cost of a false answer.
- LLM-as-judge is deliberately not used for the gate: outcomes are checked against ground-truth
  verdict + clause, which is deterministic and non-circular.

## Consequences

- (+) The failure that matters is gated at zero and visible every build.
- (-) Higher escalation volume; acceptable and intended for this domain.

## Alternatives considered

1. **Optimise answer coverage / helpfulness first.** Rejected: incentivises guessing.
2. **LLM-as-judge scoring.** Rejected for the gate: a stochastic judge for a safety metric is
   weaker than a deterministic ground-truth check.
