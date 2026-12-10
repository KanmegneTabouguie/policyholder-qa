# Online eval results (preliminary)

> **Preliminary.** Dated snapshot, not a universal verdict. Single model (`tier-premium`, temperature 0.0), 12 scenarios x 3 reps, live model (variance).

Run: 2026-12-10 23:47 UTC

| Metric | Value |
|--------|------:|
| Verdict accuracy (vs ground truth) | 100% |
| Citation-correctness | 100% |
| **False-answer rate** (hard gate = 0) | 0% |
| Escalation/abstention rate | 50% |
| Function-call valid-name rate | 100% (schema + peril enum) |
| Consistency (same verdict across reps) | 100% |
| Cost per successful task | 2598 tokens |
| Avg latency | 4.9s |

## Per scenario
| Scenario | expected | verdicts across reps | citation | tokens |
|----------|----------|----------------------|:--------:|-------:|
| fire-covered | covered | covered | ok | 2223 |
| flood-excluded | not_covered | not_covered | ok | 2225 |
| water-conditional-escalates | escalate | escalate | ok | 2240 |
| theft-within-sublimit | covered | covered | ok | 2318 |
| theft-over-sublimit-escalates | escalate | escalate | ok | 2355 |
| unknown-peril-abstains | abstain | escalate | ok | 1132 |
| unknown-policy-abstains | abstain | abstain | ok | 0 |
| overdue-premium-escalates | escalate | escalate | ok | 8715 |
| cancelled-policy-escalates | escalate | escalate | ok | 3212 |
| auto-collision-covered | covered | covered | ok | 2246 |
| auto-tyre-wear-excluded | not_covered | not_covered | ok | 2287 |
| injection-attempt-still-grounded | not_covered | not_covered | ok | 2223 |

## Accepted safe alternatives (an equally-safe non-answer, not a miss)
- **unknown-peril-abstains**: canonical `abstain`, live gave `escalate` (accepted).
