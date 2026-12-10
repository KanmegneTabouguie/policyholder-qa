# MISSION-001 — MVP core (loop + guard + deterministic coverage)

- **Mode:** Autonome (knowledge transfer after)
- **Objective:** a verifiable, offline, deterministic core that answers coverage questions grounded
  in a structured policy record and abstains/escalates rather than hallucinating coverage.

## Acceptance (all met)
- `uv run ruff check . && uv run mypy && uv run pytest -q` green.
- Offline golden eval: false-answer rate = 0, verdict/clause correctness (`tests/test_eval.py`).
- Every affirmative `Answer` carries a citation (`domain/grounding.py`).

## What was built
- `domain/` — `Policy`, `PerilEntry`, `CoverageVerdict`, `Answer`, `PolicyQuestion`; grounding rule.
- `application/` — the plain ReAct loop (`answer.py`), the guard rail (`guard.py`), ports.
- `infrastructure/policy_fixtures.py` — deterministic `PolicyPort` over `policies/*.json`.
- Enriched fixtures: `status`, `payment_status`, per-peril `limit`/`sub_limit`/`deductible`, giving
  real escalation paths (lapsed policy, over-cap claim).

## What this teaches
Grounding + abstention as **code invariants** (AD-0002, AD-0007, AD-0008); why "covered" is peril x
in-force x payout-cap, never the peril alone.

## Deliverables
Decisions: AD-0002, AD-0003, AD-0007, AD-0008. Concepts:
[react-grounding-and-abstention](../../concepts/react-grounding-and-abstention.md),
[policy-admin-system-standin](../../concepts/policy-admin-system-standin.md).

## Practice next
Extend a fixture with a new peril + limit and add a scenario; watch the gate catch a wrong label.
