# AD-0006 — LiteLLM gateway; default tier-premium = anthropic/sonnet

- **Status:** Accepted (2026-12-10)
- **Relates to:** AD-0010 (temperature 0)

## Context

The agent needs model access through a single, swappable, EU-friendly seam, and a default model
chosen on purpose rather than by habit.

## Decision

Call models through a **LiteLLM gateway** (OpenAI-compatible) behind the `LlmPort`. Tiers are
aliases: `tier-premium = anthropic/sonnet`, `tier-standard = gpt-4o-mini`. The **default is
tier-premium (anthropic/sonnet)**.

## Why

- One gateway seam: provider, key and base URL are environment config, not code.
- The default is tier-premium for two reasons, stated honestly: (1) an **operational constraint** —
  available Anthropic credit to consume; (2) it is the stronger model on this reasoning/escalation
  task. The tier is an alias, so moving to tier-standard is a config change, measured by the eval.
- Model choice is reported in `evals/RESULTS.md` so a run is attributable to the model used.

## Consequences

- (+) Provider-agnostic; cost/quality tier is a config knob with an eval behind it.
- (-) The gateway is another moving piece to run locally for the online suite (offline core needs none).

## Alternatives considered

1. **Call a provider SDK directly.** Rejected: couples code to one vendor, weakens the EU/gateway story.
2. **Default to tier-standard.** Reasonable on cost; not chosen now given the credit constraint and
   the higher stakes of a coverage answer. Revisit via the eval once credit is spent.
