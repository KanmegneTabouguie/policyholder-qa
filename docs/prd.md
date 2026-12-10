# PRD — Policyholder Q&A assistant (#3)

- **BMAD role:** Product Manager (PRD)
- **Project:** #3 (Level 0 Foundations) · single-agent · Policy Admin
- **Date:** 2026-12-10 · **Status:** draft
- **Inputs:** [project-brief.md](project-brief.md) · **French version:** [prd.fr.md](prd.fr.md)

## 1. Summary
A ReAct agent that answers a policyholder's questions about **their** policy, **grounded** in the
policy, reasoning step by step, reliable on interpretive questions (self-consistency), with
conversational memory — and that **abstains + escalates** rather than ever **hallucinating
coverage**. It learns ReAct, CoT, self-consistency, memory and tracing on top of #2's grounded
tool-calling agent.

## 2. Goals and non-goals
**Goals**
- Answer a question with a **cited, grounded** result, or **abstain + escalate**.
- Make "no hallucinated coverage" **structural**: the covered/not verdict is a deterministic lookup.
- Reason reliably on interpretive questions (CoT + self-consistency), escalate on low agreement.
- Be **measurable**: false-answer rate, citation correctness, agreement, token cost.

**Non-goals**
- No pricing / underwriting / claims decision; no writes.
- No embeddings/vector RAG (#10); no long-term memory (#11); no multi-agent (#7).

## 3. Users
| User | Need |
|------|------|
| Policyholder | a trustworthy, plain answer about their cover, or a clear hand-off |
| Policy-admin agent (human) | the escalations, with the question + policy context |
| Engineer (me) | a reference ReAct agent with grounding, abstention and self-consistency |

## 4. Scope & MVP
**In:** one ReAct agent (LangGraph) over policy tools (`get_policy`, `get_coverage`,
`get_product_info`); factual vs interpretive routing; deterministic coverage verdict; CoT +
self-consistency on interpretive questions; session memory; abstention/escalation; untrusted-content
boundary; Langfuse tracing; Streamlit chat; offline-deterministic eval + hard gates.
**Out:** as non-goals.

**MVP:** single-turn **coverage question** → deterministic verdict + cited-clause explanation, or
**abstain + escalate**. After MVP: memory, interpretive + self-consistency, fuller eval set.

## 5. The Answer (output contract)
A typed object:
- `kind`: `factual` | `interpretive`
- `verdict`: `covered` | `not_covered` | `conditional` | `abstain` | `escalate`
- `answer_text`: the LLM explanation (phrasing of a deterministic fact) **or** an advisory draft for a human
- `citations[]`: policy clause references supporting the verdict (**required unless abstain/escalate**)
- `agreement`: self-consistency agreement (interpretive only)
- `escalated`: bool · `reason`: why abstained/escalated

**Rules (safety):**
- `covered` / `not_covered` only on a **factual** question, from a deterministic lookup, **with a citation**. No citation → `abstain`.
- `conditional` (coverage depends on a fact we do not have) → **never assert covered**: **escalate** to a human, citing the exclusion (asking the fact then deciding would put the agent back in charge of coverage).
- **Interpretive coverage is never asserted** → `verdict = escalate`; `answer_text` is an advisory draft (built with self-consistency) for a human to confirm. Coverage interpretation is **human territory** (alert-not-decision — the #1 lesson).

## 6. Functional requirements
| ID | Requirement |
|----|-------------|
| FR1 | Accept a question + `policy_id` (+ optional `session_id`). |
| FR2 | Run a bounded **ReAct** loop (LangGraph) acting on the policy tools. |
| FR3 | **Route** the question: factual/coverage vs interpretive. |
| FR4 | **Factual/coverage:** the verdict comes from a **deterministic** `get_coverage` lookup; the LLM only explains and **cites the clause**. The **peril fed to the lookup must be validated against the policy's closed peril set** — unknown/ambiguous → `abstain`, never guess. |
| FR5 | **Interpretive:** CoT + **self-consistency** (N sampled reasoning paths at temperature > 0) build an **advisory draft** for a human; the agent **does not assert** an interpretive verdict → `verdict = escalate`, reporting `agreement`. |
| FR6 | **Abstain or escalate** when: no clause grounds the answer · unknown/ambiguous peril · `conditional` without the deciding fact · interpretive · invalid `policy_id`. Emit `QuestionEscalatedToHuman`. |
| FR7 | Every non-abstain/non-escalate answer carries **citations**; never assert coverage without a cited clause. |
| FR8 | **Session memory** = conversational context only (policy id + prior turns), session-scoped and minimized. **Every coverage claim is re-grounded from the policy each turn — never from memory.** |
| FR9 | **Untrusted-content boundary**: policy free-text is data, never instructions (from #2). |
| FR10 | **Langfuse trace** per request (reasoning steps, tool calls, samples, agreement, tokens). |
| FR11 | **Transparency**: answers labelled AI-generated; minimal **Streamlit chat** UI. |
| FR12 | **Data minimization** (RGPD): send only the needed policy fields to the model. |

## 7. Non-functional requirements (provisional targets)
| ID | Requirement | Target |
|----|-------------|--------|
| NFR1 (safety) | **False-answer rate** (answered when it should have abstained) | **hard gate = 0** |
| NFR2 (grounding) | Every asserted coverage cites a real clause matching the verdict | 100% |
| NFR3 (self-consistency) | Interpretive: N samples at temperature > 0 + agreement threshold; factual: temperature 0, no sampling | N ~5, agree ~4/5 (tune in Architecture) |
| NFR4 (cost) | Self-consistency applied to interpretive only; per-request token budget measured | bounded; measured |
| NFR5 (latency) | p50 end-to-end | ~5-12 s (interpretive costs more), measured |
| NFR6 (reliability) | A failing tool degrades to abstain/escalate, never crashes | no unhandled error |
| NFR7 (security) | Untrusted-content isolation; no secrets in prompts | injection test passes |
| NFR8 (observability) | Every request traced | 100% |
| NFR9 (quality) | Hexagonal, typed, `mypy --strict`, offline tests; online eval opt-in | CI gate green |

> **Honesty on NFR1.** The CI hard gate proves the **deterministic** abstention/escalation logic
> (routing to a cited lookup, unknown-peril → abstain, interpretive/conditional → escalate). The
> residual false-answer risk lives on the **model-driven** paths (peril extraction, routing,
> interpretive drafting) which are **measured online**, not gated in CI (non-deterministic).

## 8. Governance — AI Act
**Limited-risk (transparency):** an assistant, not an automated decision *on* the policyholder (no
pricing/claims/underwriting) → not Annex-III high-risk. Because wrong coverage info is harmful, three
controls are **hard regardless of tier**:
- **Transparency** — output labelled AI-generated (FR11).
- **Human oversight** — abstain on ungrounded; **interpretive and `conditional` coverage always escalate** to a human (the agent drafts, the human decides, FR5-6).
- **Grounding** — deterministic coverage verdict + cited clause (FR4, FR7); no hallucinated coverage.
- **Data governance (RGPD)** — minimization (FR12); untrusted-content containment (FR9); no new PII store.

## 9. Evaluation & FinOps
**Golden dataset** (~12-15 cases): factual covered / not-covered · `conditional` (expected: ask or
**escalate**) · missing clause → **abstain** · unknown/ambiguous peril → **abstain** · deductible ·
renewal · out-of-policy → **abstain** · invalid `policy_id` → **abstain** · **any interpretive →
expected `escalate`** (its ground truth is "escalate", which keeps the eval objective and safe) ·
injection in policy text · a multi-turn follow-up. Each with `policy_id`, expected verdict/abstention,
and expected clause.

**Metrics (two abstention error types named):**
- **False-answer rate** (dangerous): **hard gate = 0**.
- **Over-abstention rate**: minimize (not a gate).
- Verdict correctness vs golden; **citation correctness** (cited clause supports the verdict).
- **Self-consistency agreement** (interpretive).
- **Cost per answer** + latency.

**Offline (CI gate, deterministic):** factual verdicts, abstention logic and citation checks (the
code-decided parts) over policy fixtures + a scripted model. **Online (local/opt-in):** interpretive
reasoning quality + self-consistency agreement with the real model.

**FinOps:** self-consistency is N× cost → interpretive only; measure **quality-per-token** (is N=5
worth it vs N=3?); `tier-premium` default (benchmark-justified as in #2), cheaper fallback.

## 10. Dependencies (platform)
LiteLLM gateway (EU) · Langfuse · **Redis** (session memory) · policy fixtures · #1 MCP server
(optional). No vector DB / embeddings at this stage.

## 11. Risks & assumptions
| Risk | Mitigation |
|------|------------|
| Hallucinated coverage (critical) | deterministic verdict + abstention + false-answer hard gate |
| Prompt injection via policy text | untrusted-content boundary (FR9) |
| Over-confidence on interpretation | self-consistency + escalate on low agreement (FR5-6) |
| Self-consistency cost | interpretive only; measured quality-per-token (§9) |
| Memory leakage/bloat | session-scoped, minimized, no long-term store |

## 12. Success criteria
A policyholder question returns a **grounded, cited** answer **or** an **abstention + escalation**;
coverage is **never asserted without a cited clause**; **interpretive and conditional coverage are
always escalated** (advisory draft for a human); every request is traced and its cost measured; the
eval gate holds **false-answer rate = 0** on the deterministic paths.

## 13. Next (BMAD)
Architecture (LangGraph ReAct graph; factual/interpretive routing; deterministic `get_coverage`;
self-consistency aggregation; session memory; escalation; hexagonal; ADRs incl. the framework
decision and the temperature split — 0 for the explanation, > 0 for self-consistency; threat model)
→ sharded stories. Likely its own repo `policyholder-qa`.
