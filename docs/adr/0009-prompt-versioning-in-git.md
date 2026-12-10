# AD-0009 — Prompts code-versioned in git; traces tagged with the prompt version

- **Status:** Accepted (2026-12-10)
- **Relates to:** AD-0006 (gateway), AD-0001 (tracing via nodes)

## Context

A run's behaviour depends on the exact prompt used. We need to attribute a result to a prompt and
detect silent prompt drift, without adding a prompt-management service for one agent.

## Decision

Keep prompts **in git as the source of truth** (`infrastructure/litellm_llm.py`). Expose a
`prompt_identity()` of `{prompt_version, prompt_hash}` where the hash is derived from the actual
prompt text, and attach it to each trace as a `prompt` event. No external prompt registry (YAGNI for
a single-agent project; revisit if prompts are shared across agents).

## Why

- Any edit to the prompt changes the hash, so a traced run is attributable to the exact text used.
- Prompts live beside the code that uses them and are reviewed in the same PR.
- Avoids a prompt-management dependency that this project does not yet need.

## Consequences

- (+) Reproducibility and drift detection with zero extra infrastructure.
- (-) Cross-agent prompt reuse would eventually want a shared registry (future, not now).

## Alternatives considered

1. **Langfuse (or similar) prompt management.** Deferred: useful when non-engineers edit prompts or
   many agents share them; overkill here. The trace tagging already gives attribution.
