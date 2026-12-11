# policyholder-qa

**Project #3** · a **ReAct** agent that answers a policyholder's questions about **their** policy,
**grounded** in the policy, and that **abstains + escalates** rather than ever **hallucinating
coverage**. Builds on #2 (grounding, eval, FinOps).

Status: **MVP core + live adapters.** Deterministic coverage + ReAct loop + guard + abstention, now
wired to a LangGraph runtime, a LiteLLM Reason node (tier-premium = anthropic/sonnet, temperature 0),
a Streamlit chat, and an online eval suite. The offline core and its false-answer gate stay
framework-free and run in CI; the online suite is opt-in/nightly.

## System design

![policyholder-qa system design](docs/architecture.png)

**Hexagonal**: the domain (grounding + guard) and the ReAct loop are pure and depend only on
**ports** (`LlmPort`, `PolicyPort`, `TracePort`); LangGraph, LiteLLM, the fixture `PolicyPort`, Redis
and Langfuse are **adapters**. Full view: [docs/architecture.md](docs/architecture.md). Regenerate the
diagram: `uv run --with diagrams python docs/architecture_diagram.py` (needs graphviz `dot`).

## Proof (real runs)

The live chat: a grounded answer that **cites the clause**, and a deterministic **escalation** when
a claim exceeds the payout cap (never asserts coverage it should not):

![Streamlit: a grounded cited answer + an escalation](blog/public/proof/streamlit.png)

Online evaluation against the real model (anthropic/sonnet), 12 scenarios × 3 reps —
**0% false-answer rate**, 100% verdict accuracy and citation-correctness:

![Online eval results](blog/public/proof/online-eval.png)

The offline gate (false-answer rate = 0) passing in the test suite:

![Offline test suite + scorecard](blog/public/proof/tests-terminal.png)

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

## Run it live (needs a LiteLLM gateway)
```bash
cp .env.example .env            # set LITELLM_BASE_URL + LITELLM_API_KEY
uv run --extra ui streamlit run streamlit_app.py     # grounded chat UI
uv run python -m evals.online_eval                   # real agent vs benchmark -> evals/RESULTS.md
```
The model is reached through a **LiteLLM gateway** (OpenAI-compatible); tiers are aliases
(`tier-premium = anthropic/sonnet`, default). The composition root is `src/policyholder_qa/app.py`.

## Layout (hexagonal)
```
policies/                 structured policy fixtures = Policy Admin System stand-in
src/policyholder_qa/
  domain/        PolicyQuestion, Answer, CoverageVerdict, Citation + grounding/abstention rules
  application/   ports + the ReAct loop (answer.py) + the guard rail (guard.py)
  infrastructure/ policy_fixtures (PolicyPort) · graph (LangGraph) · litellm_llm (Reason)
                 · langfuse_trace · settings
evals/           declarative benchmark (scenarios.yaml) + protocol + scorers + online_eval
streamlit_app.py grounded chat demo
```

## Docs
- BMAD (bilingual): [project-brief](docs/project-brief.md) · [prd](docs/prd.md) ([fr](docs/prd.fr.md)) ·
  [architecture](docs/architecture.md) ([fr](docs/architecture.fr.md)) ·
  [stories](docs/stories.md) ([fr](docs/stories.fr.md))
- Decisions: [ADRs](docs/adr/README.md) (AD-0001 … AD-0010)
- Learning: [docs/learning](docs/learning/index.md) (concepts + missions)

CI runs the **offline, deterministic** suite (real policy fixtures + a scripted model + the LangGraph
≡ plain-loop equivalence check), so it stays stable. The **online** suite (real model via LiteLLM) is
opt-in and nightly (`.github/workflows/online.yml`).
