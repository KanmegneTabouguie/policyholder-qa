# AD-0004 — Forced tool-call schema with a closed peril enum

- **Status:** Accepted (2026-12-10)
- **Relates to:** AD-0002 (deterministic grounding), AD-0010 (temperature 0)

## Context

The Reason node must pick exactly one next step and must not drift into free-form prose that the
loop cannot act on.

## Decision

Offer the model a **forced tool-call schema** (`tool_choice="required"`) with three actions:
`get_coverage(peril)`, `propose_answer(verdict, text)`, `escalate(reason)`. The `peril` argument is
an **enum over the policy's own perils**, and `verdict` is an enum over `covered/not_covered/
conditional`. Anything the parser cannot map (unknown tool, invalid verdict, no tool call) becomes
an `Escalate`, never a guess.

## Why

- The peril enum means the model **cannot invent a peril** — function-call valid-name rate is 100%
  by construction, and an out-of-policy peril is impossible rather than merely unlikely.
- A forced tool-call keeps every step machine-actionable and traceable.
- Failing closed (parse ambiguity -> escalate) keeps the safety property on the model's bad days.

## Consequences

- (+) Structurally valid tool calls; no free-text parsing of the model's intent.
- (+) The closed set makes the loop and its tests small and exhaustive.
- (-) Adding a capability means adding a tool + schema (intentional friction).
- (-) A peril *outside* the policy's set cannot be looked up, so the live model **escalates** it
  rather than abstaining (the deterministic core abstains via an `unknown_peril` lookup). Both are
  safe non-answers; the benchmark accepts either for out-of-policy perils (see the eval concept doc).
  This divergence was found by the live online eval, not assumed.

## Alternatives considered

1. **Free-form ReAct text parsed with regex.** Rejected: brittle, and lets the model name perils
   that are not in the policy.
2. **`tool_choice="auto"`.** Rejected: the model can answer without grounding; we force a decision.
