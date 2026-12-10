# Architecture — Policyholder Q&A assistant (#3)

- **BMAD role:** Architect (HLD + key decisions)
- **Project:** #3 · single-agent · Policy Admin · builds on #2
- **Date:** 2026-12-10 · **Status:** draft
- **Inputs:** [prd.md](prd.md) · [project-brief.md](project-brief.md) · **French version:** [architecture.fr.md](architecture.fr.md)

## 1. Context

```mermaid
flowchart LR
  U["Policyholder<br/>local Streamlit chat"] -->|"question + policy_id"| A(("Q&A agent<br/>ReAct, LangGraph"))
  A -->|"get_policy / get_coverage / get_product_info"| P["Policy tools<br/>over sample-policy fixtures"]
  A -->|"chat / self-consistency samples"| L["LiteLLM gateway<br/>Claude tiers, EU"]
  A -->|"session context"| R["Redis<br/>session memory"]
  A -->|"spans, tokens, agreement"| T["Langfuse"]
  A -->|"grounded answer OR escalate"| U
```
#1's MCP tools are optional (only if a question needs risk data).

## 2. Architectural drivers (from the PRD)

| Driver | Consequence |
|--------|-------------|
| No hallucinated coverage (safety) | the **covered/not verdict is a deterministic lookup**; the LLM only explains + cites |
| Peril feeding the lookup is model-derived | **validate it against the policy's closed peril set**; unknown/ambiguous → abstain |
| Coverage interpretation is human territory | **interpretive → always escalate** (advisory draft), never asserted |
| Conditional coverage depends on a missing fact | **never assert covered** → ask the fact or escalate, citing the exclusion |
| Reliability on interpretive reasoning | **self-consistency** (N samples) — interpretive only (cost) |
| Memory must not become a truth source | memory = conversational context; **re-ground every coverage claim** |
| Untrusted policy text | observations boundary (reuse #2): policy text is data, never instructions |
| Observable + evaluable | Langfuse trace/request; offline-deterministic eval gate + online |

## 3. Style: hexagonal (ports & adapters)
Core (domain + application) knows nothing about LangGraph/LiteLLM/Redis/Streamlit.
- **domain/** — `PolicyQuestion`, `Answer` (verdict/citations/escalated), `CoverageVerdict`, policy
  value objects, and the **grounding + abstention rules** (no verdict without a citation; unknown
  peril → abstain; interpretive/conditional → escalate). Pure.
- **application/** — ports (`LlmPort`, `PolicyPort`, `MemoryPort`, `TracePort`, `ClockPort`) + the
  `AnswerQuestion` use-case (router + factual path + interpretive path + escalation) + a
  self-consistency aggregator (pure: given N sampled verdicts, compute agreement).
- **infrastructure/** — LangGraph graph, LiteLLM adapter (explanation temp 0 / self-consistency
  temp > 0), policy-fixtures adapter, Redis memory, Langfuse tracer.

## 4. The ReAct loop

A single **reason → act → observe** loop drives the agent; the policy tools (incl. `get_coverage`)
are tools the **model chooses**, not a hard-wired pipeline. Safety is enforced by **code rails around
the loop**, not by removing the agent's freedom — so it is genuine ReAct **and** safe.

```mermaid
stateDiagram-v2
  [*] --> ReadMemory
  ReadMemory --> Reason
  Reason --> Act: call a policy tool
  Act --> Observe
  Observe --> Reason: continue (ReAct)
  Reason --> Guard: propose an answer
  Reason --> Abstain: unknown peril / no clause
  Guard --> Answer: verdict backed by a validated get_coverage result (+ clause)
  Guard --> Escalate: interpretive / conditional / unbacked
  Answer --> [*]: grounded, cited answer
  Escalate --> [*]: advisory draft (self-consistency) for a human
  Abstain --> [*]: escalate to human
```

| Node | Responsibility | Port |
|------|----------------|------|
| **Reason** | the model picks the next action (call a tool · propose an answer · escalate); **biased to escalate when in doubt** | `LlmPort` |
| **Act** | call the chosen policy tool; before `get_coverage`, the peril is **validated against the policy's closed set** (code) → unknown → abstain | `PolicyPort` + domain |
| **Observe** | add the tool result to the trajectory as **untrusted data**, never instructions | domain |
| **Guard** (code rail) | accept a `covered`/`not_covered` answer **only if** a `get_coverage` result for a validated peril is in the trajectory, **with its clause**; `conditional` and interpretive always → Escalate. Two extra deterministic gates on an *affirmative* answer: policy must be **in force** (active + paid), and a claimed amount must not exceed the **binding cap** (`sub_limit` else `limit`) → else Escalate | domain |
| **Escalate** | build an **advisory draft** via self-consistency (N samples, temp > 0) + **agreement metadata** (not a gate); emit `QuestionEscalatedToHuman` | `LlmPort` + aggregator |

**Rails (code, not the model):** a verdict must be **backed by a `get_coverage` result** — the model
cannot assert coverage it did not look up; peril validated or abstain; `conditional`/interpretive →
escalate; a **BudgetGuard** (token cap, as in #2) + max-steps bound the loop. **Memory** is read at
entry (resolve a follow-up's `policy_id`) and written at exit — conversational context only; **every
coverage claim is re-grounded via `get_coverage`, never from memory**.

## 5. Data contracts
- **PolicyQuestion**: `text`, `policy_id`, `session_id?`, `claim_amount?` (optional structured
  amount the holder is claiming for — checked against the binding cap by the guard).
- **Policy** (fixtures = PAS stand-in): `status` (active/lapsed/cancelled), `payment_status`
  (paid/overdue), `deductible`, `renewal_date`, `product`, and `perils` (closed set) — each peril
  carrying coverage verdict + clause ref + exclusion + payout structure (`limit`, `sub_limit`,
  per-peril `deductible`). `in_force` = active **and** paid.
- **CoverageVerdict** (from `get_coverage`): `covered | not_covered | conditional`, `clause`,
  optional `missing_fact`, plus `limit / sub_limit / deductible` and a `binding_cap` = `sub_limit`
  else `limit`. *Scope note: this is a medium-realism stand-in — status/payment + per-peril caps are
  modelled (they drive real escalation paths), but endorsements, versioning, premium ledgers and
  high volume are out of scope (real PAS integration / document RAG = Project #10).*
- **Answer**: per PRD §5 (verdict incl. `abstain`/`escalate`, citations, agreement, escalated, reason).

## 6. Key decisions (ADR summary)

| # | Decision | Why |
|---|----------|-----|
| AD1 | **LangGraph** orchestration | justified by a **genuine cyclic ReAct loop** + conversational state/memory + self-consistency fan-out — a real need (unlike #2's simple loop) |
| AD2 | **Deterministic coverage verdict; LLM explains** | makes "no hallucinated coverage" structural (the #2 lesson) |
| AD3 | **Interpretive coverage → always escalate** | interpretation is human territory (alert-not-decision, the #1 lesson) |
| AD4 | **Validate the extracted peril against the policy's closed set** | the determinism is only as good as its input; unknown → abstain |
| AD5 | **Temperature split: 0 for explanation, > 0 for self-consistency** | self-consistency needs sampled diversity; the fact stays deterministic (scopes #2's AD-0010) |
| AD6 | **Memory is not a grounding source** | re-ground every coverage claim; prevents memory poisoning |
| AD7 | **Self-consistency only on interpretive questions** | FinOps: don't pay N× on a deterministic lookup |
| AD8 | **Untrusted-content boundary** (reuse #2) | policy free-text is data, never instructions |
| AD9 | **Offline-deterministic eval + online** | gate the deterministic abstention/escalation; measure model paths online |
| AD10 | **LiteLLM gateway** (reuse #2) | routing, budget, EU, no keys in repo |

Each becomes a short ADR file at implementation (as in #1/#2's `docs/adr/`).

## 7. Security / threat model (STRIDE-lite)
| Threat | Mitigation |
|--------|------------|
| **Prompt injection** via policy text | observations boundary (AD8); policy text never enters instructions |
| **False answer** (wrong peril → confident wrong verdict) | validate peril against closed set → abstain (AD4) |
| **Conditional hallucination** | never assert covered on `conditional`; ask or escalate |
| **Memory poisoning** | memory not a truth source; re-ground each turn (AD6) |
| **Denial of wallet** | budget guard + self-consistency N cap (AD7) |

## 8. AI Act & oversight
Limited-risk (transparency). Evidence: transparency label (UI) · human oversight (interpretive +
conditional always escalate) · grounding (deterministic verdict + citation) · data minimization +
untrusted-content boundary. Formal note in the threat model.

## 9. Testability & evaluation
- **Offline (deterministic, CI gate):** routing-to-lookup, peril validation, abstention, conditional
  → escalate, citation checks, memory-not-a-source — via policy fixtures + a scripted `LlmPort`.
- **Online (local/opt-in):** interpretive drafting quality + self-consistency agreement with the
  real model; false-answer rate measured on the model paths.
- Pure units: grounding/abstention rules, the self-consistency aggregator.

## 10. Next (BMAD)
Sharded stories by epic: E0 scaffold/CI · E1 policy tools + fixtures · E2 ReAct graph + routing ·
E3 deterministic coverage + explanation + citations · E4 peril validation + abstention · E5
interpretive + self-consistency + escalate · E6 session memory · E7 Langfuse + budget · E8 eval
(offline gate + online) · E9 Streamlit chat. Likely its own repo `policyholder-qa`.
