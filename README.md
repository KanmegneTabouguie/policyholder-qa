# policyholder-qa

**Project #3** · a **ReAct** agent that answers a policyholder's questions about **their** policy,
**grounded** in the policy, and that **abstains + escalates** rather than ever **hallucinating
coverage**. Builds on #2 (grounding, eval, FinOps).

Status: **MVP core** (deterministic coverage + ReAct loop + guard + abstention). Live adapters
(LangGraph, LiteLLM, Streamlit) and the online eval are the next stories.

## The safety design (why you can trust the answer)
- The **covered/not-covered verdict is a deterministic lookup** (`get_coverage`) over structured
  policy data — a **stand-in for the insurer's Policy Admin System** (in real life coverage is read
  from a policy database/API, not parsed from PDFs — document RAG is Project #10). The LLM only
  **explains** and **cites the clause**.
- A **code guard** accepts a `covered/not_covered` answer **only if** it is backed by a
  `get_coverage` result with a clause; anything else (interpretive, `conditional`, unknown peril,
  unknown policy) → **abstain or escalate to a human**. Coverage interpretation is human territory.
- Two further **deterministic gates** stop an unsafe *affirmative* answer even when the peril is
  covered: the policy must be **in force** (`status=active` **and** `payment_status=paid` — a
  lapsed or unpaid policy covers nothing), and a claimed amount must not exceed the **binding payout
  cap** (`sub_limit` else `limit`) — an over-cap claim is a partial settlement, so it escalates to a
  human adjuster. The policy fixtures carry `status / payment_status / limit / sub_limit / deductible`
  per the PAS stand-in, so these gates run on structured facts, never on the model's judgement.

## Quick start (clone, verify — offline, no keys)
```bash
git clone <this-repo> policyholder-qa
cd policyholder-qa
uv sync
uv run pytest -q          # deterministic offline tests incl. the eval gate
uv run ruff check . && uv run mypy
```

## Layout (hexagonal)
```
policies/                 structured policy fixtures = Policy Admin System stand-in
src/policyholder_qa/
  domain/        PolicyQuestion, Answer, CoverageVerdict, Citation + grounding/abstention rules
  application/   ports + the ReAct loop (answer.py) + the guard rail (guard.py)
  infrastructure/ policy-fixtures adapter (PolicyPort); LiteLLM / LangGraph / Streamlit added next
```

## Docs (BMAD) · bilingual
- [project-brief](docs/project-brief.md) · [prd](docs/prd.md) ([fr](docs/prd.fr.md)) ·
  [architecture](docs/architecture.md) ([fr](docs/architecture.fr.md)) ·
  [stories](docs/stories.md) ([fr](docs/stories.fr.md))

Tests are **offline and deterministic** (real policy fixtures + a scripted model), so CI stays
stable. Live/online testing is a planned opt-in suite.
