# Stories — Policyholder Q&A assistant (#3)

- **BMAD role:** Scrum Master (sharded backlog)
- **Project:** #3 · single-agent · Policy Admin
- **Date:** 2026-12-10 · **Status:** draft
- **Inputs:** [prd.md](prd.md) · [architecture.md](architecture.md) · **French version:** [stories.fr.md](stories.fr.md)

Grouped by epic (E0-E9). Each story has acceptance criteria (AC) and a **Traces** link to a PRD
requirement or architecture decision. `★` = **MVP** (PRD §4: single-turn coverage question →
deterministic cited answer, or abstain + escalate).

## Epic overview
| Epic | Theme |
|------|-------|
| E0 | Foundations & CI |
| E1 | Policy tools + fixtures |
| E2 | ReAct loop (reason/act/observe) |
| E3 | Deterministic coverage + explanation + citations |
| E4 | Peril validation + abstention |
| E5 | Interpretive + self-consistency + escalate |
| E6 | Session memory |
| E7 | Tracing + budget |
| E8 | Evaluation (offline gate + online) |
| E9 | Streamlit chat |

**MVP:** S0.1, S0.2, S1.1, S1.2, S2.1, S2.2, S2.3, S3.1, S3.2, S4.1, S4.2, S7.2, S8.1, S8.2, S9.1.

## E0 — Foundations & CI
- ★ **S0.1** Scaffold (uv, hexagonal `domain/application/infrastructure`, ruff + mypy --strict + pytest green). *Traces:* NFR9.
- ★ **S0.2** CI gate (ruff + mypy + pytest, + security like #1/#2). *Traces:* NFR9.
- **S0.3** Env settings (LiteLLM, Langfuse, Redis, token cap, model tier `tier-premium`); no secrets; `.env.example`. *Traces:* AD10.

## E1 — Policy tools + fixtures
- ★ **S1.1** **Policy KB = structured fixtures standing in for the insurer's Policy Admin System** (in real life coverage is read from structured policy data via an API, **not** parsed from PDFs — document RAG is #10). `policies/*.json`: per `policy_id` → product, **perils as a closed set**, per-peril `{verdict: covered|not_covered|conditional, clause_ref, exclusion?}`, `deductible`, `renewal_date`. 3-5 policies, varied coverage/exclusions, **synthetic (no real PII)**. *Traces:* §5, AD2.
- ★ **S1.2** `PolicyPort` + adapter: `get_policy`, **`get_coverage` (deterministic verdict + clause, optional missing_fact)**; unit-tested against fixtures. *Traces:* AD2, FR4.
- **S1.3** `get_product_info` (generic IPID explanation) — **post-MVP** (not needed for policy-specific coverage answers). *Traces:* §5.

## E2 — ReAct loop
- ★ **S2.1** Domain contracts: `PolicyQuestion`, `Answer`, `CoverageVerdict`, `Citation` + grounding/abstention rules (no verdict without a citation). Pure, unit-tested. *Traces:* §5, AD2.
- ★ **S2.2** LangGraph **ReAct loop** (Reason → Act → Observe → Guard, bounded). A scripted `LlmPort` run terminates via each exit (answer / abstain / escalate). *Traces:* FR2, AD1.
- ★ **S2.3** Reason node (model picks the next action; **escalate-when-in-doubt** bias); untrusted tool text never enters instructions (test). *Traces:* FR2, FR9, AD8.

## E3 — Deterministic coverage + explanation + citations
- ★ **S3.1** **Guard rail**: accept a `covered/not_covered` answer **only if** a `get_coverage` result for a validated peril is in the trajectory (with clause); **anything unbacked (incl. interpretive) → escalate** — this *is* interpretive detection (no draft yet in MVP). *Traces:* FR7, AD2, AD3.
- ★ **S3.2** Explain node (temp 0): phrase the verdict + **cite the clause**; adds no fact absent from the verdict. *Traces:* FR4, AD5.

## E4 — Peril validation + abstention
- ★ **S4.1** Validate the extracted peril against the policy's **closed set** → unknown/ambiguous → **abstain**, never guess. *Traces:* FR4, AD4.
- ★ **S4.2** Abstention/escalation: emit `QuestionEscalatedToHuman` with a `reason`; nothing asserted. *Traces:* FR6.

## E5 — Interpretive + self-consistency + escalate
- **S5.1** Self-consistency **aggregator** (pure: N sampled verdicts → agreement metadata). *Traces:* AD7.
- **S5.2** Interpretive path: **adds the advisory draft** to escalations — N samples (temp > 0) → draft + agreement; still **always escalate** (never assert). (MVP already escalates interpretive via S3.1 without a draft.) *Traces:* FR5, AD3, AD5.

## E6 — Session memory
- **S6.1** `MemoryPort` + Redis adapter (session context); no-op if Redis unset. *Traces:* FR8.
- **S6.2** Follow-up resolution + **re-grounding**: resolve `policy_id` from memory; **re-ground coverage via `get_coverage` each turn, never from memory**; if the policy is **ambiguous/unresolved → re-confirm with the user or abstain** (no guessing). *Traces:* FR8, AD6.

## E7 — Tracing + budget
- ★ **S7.1** `TracePort` + Langfuse: one trace/request (reasoning steps, tool calls, samples, agreement, tokens); no-op when unset. *Traces:* FR10, NFR8.
- ★ **S7.2** **BudgetGuard** (token cap) + max-steps: over cap → stop + escalate. *Traces:* NFR4.

## E8 — Evaluation
- ★ **S8.1** Golden dataset (~12-15, PRD §9): factual covered/not, `conditional`→escalate, missing-clause/unknown-peril/out-of-policy/invalid-id → abstain, interpretive → escalate, injection, follow-up. *Traces:* §9.
- ★ **S8.2** **Offline eval gate** (deterministic: routing-to-lookup, peril validation, abstention, conditional→escalate, citation, memory-not-source) with **false-answer rate = 0** hard gate on deterministic paths. *Traces:* NFR1, §9.
- **S8.3** **Online eval** (real model: interpretive drafting + self-consistency agreement + false-answer rate on model paths); opt-in; writes `evals/RESULTS.md`. *Traces:* §9.

## E9 — Streamlit chat
- ★ **S9.1** Minimal local chat: question + `policy_id` → grounded cited answer **or** an escalation notice; **AI-explained / policy-sourced** label. *Traces:* FR11.
- **S9.2** Escalation UX + transparency: show "escalated to human" + the advisory draft; multi-turn chat. *Traces:* FR11, §8.

## Suggested sequence
1. **Foundations:** S0.1 → S0.2 → S0.3.
2. **Tools + core:** S1.1 → S1.2 → S2.1 → S2.2 → S2.3.
3. **Safe answering (MVP):** S3.1 → S3.2 → S4.1 → S4.2 → S7.2 → S8.1 → S8.2 → S7.1 → S9.1. **MVP done.**
4. **Interpretive + memory:** S5.1 → S5.2 → S6.1 → S6.2.
5. **Online eval + polish:** S8.3 → S9.2.

## Reuse of #2
The untrusted-content boundary (AD8), the LiteLLM adapter (AD10) and the budget guard are
**copied/adapted into #3 now** (not a shared library yet); a shared "agent-spine" package is
extracted later, at the **third** consumer (rule of three) — avoids a premature abstraction over two
projects.

## Next (BMAD)
Dev + QA per story in a dedicated repo `policyholder-qa`, behind the CI gate (S0.2); ADRs
(AD1-AD10) written as `docs/adr/` files as implemented, following #1/#2.
