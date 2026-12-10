# Policy Admin System stand-in (structured coverage)

## What a real insurer actually reads

A production answer to "am I covered?" does not come from parsing a PDF at question time. It comes
from a **Policy Admin System** (Guidewire, Duck Creek, in-house): a structured record of the policy,
its status, its guarantees, limits, deductibles and endorsements, reachable by API. Coverage is a
*data lookup*, not a reading-comprehension task.

## How this repo models it

`policies/*.json` is that record, read through `PolicyPort` (`infrastructure/policy_fixtures.py`):

```json
{
  "policy_id": "HOME-001", "status": "active", "payment_status": "paid", "deductible": 150,
  "perils": {
    "fire":  {"verdict": "covered", "clause": "CG-4.1", "limit": 300000},
    "theft": {"verdict": "covered", "clause": "CG-6.1", "limit": 50000, "sub_limit": 2000},
    "water_damage": {"verdict": "conditional", "clause": "CG-5.2", "exclusion": "... vacant > 30 days"},
    "flood": {"verdict": "not_covered", "clause": "CG-7.3"}
  }
}
```

`get_coverage(policy_id, peril)` returns a `CoverageVerdict` with the status, clause, optional
exclusion, and the payout structure (`limit / sub_limit / deductible`). Unknown policy/peril are
explicit statuses, never a guess.

## Why "covered" is never just the peril

Three facts combine, and all three live in the record, not in the model:
- the peril's verdict + clause,
- whether the policy is **in force** (`status == active` AND `payment_status == paid`),
- whether the claim fits under the **binding cap** (`sub_limit` else `limit`).

The guard checks all three deterministically; a lapsed policy or an over-cap claim escalates even
on a "covered" peril.

## Scope (honest)

Medium-realism: status/payment + per-peril caps are modelled because they drive real escalation
paths. Out of scope for #3: endorsements as data, versioning, premium ledgers, large volume, and the
actual policy wording. Real PAS integration and document RAG are **Project #10**.

## Where to look
`policies/*.json`, `infrastructure/policy_fixtures.py`, `domain/models.py`. Decision: AD-0003.
