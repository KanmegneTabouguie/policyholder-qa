# Project Brief — Policyholder Q&A assistant (ReAct + CoT + self-consistency + memory)

- **BMAD role:** Analyst
- **Project:** #3 (Level 0 Foundations) · **Type:** single-agent
- **Domain:** Insurance · **Bounded context:** Policy Admin
- **Date:** 2026-12-10 · **Status:** draft (reviewed)
- **Builds on:** #2 (grounding, eval, FinOps, MCP client patterns). **#1 is marginal/optional** (only if a question needs risk data, e.g. geocoding a peril location).

## Problem / why this exists
A policyholder asks questions about *their* policy: "Am I covered for water damage?", "What is my
deductible?", "Is a burst pipe covered while the home was vacant?". The assistant must answer
**grounded in the policy**, reason **step by step**, stay **reliable** on interpretive answers,
**remember the conversation**, and **abstain + escalate** when it cannot ground an answer. Cardinal
rule: **never hallucinate coverage** — telling someone they are covered when they are not is harmful.

This is where the *reasoning* skills are learned on top of #2's tool-calling agent: **ReAct**
(reason→act→observe), **Chain-of-Thought**, **self-consistency**, **conversational memory**, and
**Langfuse tracing**.

## Bounded context
**Policy Admin.** It *answers questions about a policy*; it does **not** price, underwrite, or decide
claims.

## Ubiquitous language
| Term | Meaning |
|------|---------|
| **Policy** | the contract held by the policyholder (its specific terms) |
| **Coverage** | whether a peril/loss is protected by *this* policy |
| **Exclusion** | what is explicitly not covered |
| **Deductible / excess** | amount the policyholder bears before cover applies |
| **Endorsement / Renewal** | an amendment / the renewal date and terms |
| **IPID** | standardized product information (generic, not policy-specific) |
| **Abstention** | the assistant declines to answer (insufficient grounding or low agreement) and escalates |

## The data & tools (decided in review)
- **Policy source = structured sample-policy fixtures** (per `policy_id`), separate from generic
  product info (IPID).
- The ReAct agent acts on **its own policy tools**: `get_policy(policy_id)`,
  `get_coverage(policy_id, peril)` (returns a **deterministic** covered / not-covered / conditional
  verdict **+ the clause reference**), and `get_product_info` (generic IPID). #1's risk-data tools
  are optional.

## Capability → event
`answer_policyholder_question` → `PolicyholderQuestionAnswered` (grounded + cited) **or**
`QuestionEscalatedToHuman` (cannot ground / low self-consistency agreement).

## How grounding works here (the #2 lesson applied)
A free-text answer is harder to ground than #2's copied fields, so:
- **Factual / coverage questions:** the **covered / not-covered verdict comes from a deterministic
  lookup** (`get_coverage`); the LLM only **explains** it and **cites the clause**. The critical
  fact is code-decided → "no hallucinated coverage" is structural.
- **Interpretive questions** (reasoning over several clauses/exclusions): **CoT + self-consistency**
  (sample N reasoning paths, require agreement); **abstain + escalate on low agreement**.
- **Self-consistency is applied only to interpretive questions**, never to deterministic lookups
  (cost discipline).

## Scope
**In:** one **ReAct** agent (LangGraph) over the policy tools; CoT; self-consistency on interpretive
questions; **session memory**; grounding (deterministic coverage fact + cited clause);
**abstention/escalation**; untrusted-content boundary (from #2); Langfuse tracing; token/cost
measurement; a minimal **Streamlit chat** UI; an **offline-deterministic eval** with hard gates.

**Out:** full RAG with embeddings/vector DB (**#10**); any pricing/underwriting/claims decision;
writes; long-term semantic/episodic memory (**#11**); multi-agent (**#7**).

### MVP cut
**MVP:** single-turn **coverage question** → deterministic verdict + a cited-clause explanation, or
**abstain + escalate** if no clause grounds it. **After MVP:** conversational memory, interpretive
questions with self-consistency, the fuller eval set.

## Consumes (platform)
LiteLLM gateway (Claude tiers, EU; `tier-premium` default) · Langfuse · Redis (session memory) ·
shared-infra · **Authentik SSO** (UI protected, from #2 onward). #1 MCP server optional.

## Framework pre-selection (grid)
**LangGraph** — justified by concrete triggers (cyclic ReAct, conversational state/memory,
self-consistency fan-out + aggregation), **not** a learning default. Formalized as an ADR at the
Architecture stage. Grid: `02-quote-assistant/docs/learning/concepts/framework-selection.md`.

## Governance — AI Act
**Limited-risk (transparency):** a policyholder assistant, not an automated decision *on* the person
(no pricing/claims/underwriting), so not Annex-III high-risk. But because wrong coverage info is
harmful, three controls are **hard requirements regardless of tier**: **grounding** (deterministic
coverage fact, no hallucination), **abstention/escalation** (human oversight), **transparency**
(disclose it is AI). RGPD: minimize policyholder data sent to the model; prompt-injection containment
on policy free-text (from #2).

## Success criteria & eval
Given a question: a **grounded, cited** answer **or** an **abstention + escalation**; the agent
**never asserts coverage it cannot ground**. Eval on a **golden dataset** (question, `policy_id`,
expected answer/abstention, expected clause), with two abstention error types named and prioritized:
- **False-answer rate** (should have abstained but answered — the **dangerous** error): **hard gate = 0**.
- **Over-abstention rate** (could have answered but abstained): minimize, not a hard gate.
Plus: grounding/citation correctness, self-consistency agreement (interpretive), token cost/latency.

## Risks & assumptions
- **Hallucinated coverage** (critical) → deterministic coverage verdict + abstention + hard eval gate.
- **Prompt injection** via policy free-text → untrusted-content boundary (from #2).
- **Over-confidence** on interpretive questions → self-consistency + escalate on low agreement.
- **Cost of self-consistency** (N× tokens) → interpretive questions only; measure quality-per-token.
- **Memory leakage/bloat** → session-scoped, minimized, no long-term store yet.

## Next (BMAD)
PRD (FRs/NFRs, AI-Act tier, eval criteria incl. false-answer/over-abstention + self-consistency,
FinOps budget for N-sampling) → Architecture (LangGraph ReAct graph + policy tools + deterministic
coverage + self-consistency aggregation + memory + escalation; ADRs incl. framework; threat model) →
sharded stories. Likely its own repo `policyholder-qa`.
