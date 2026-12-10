# AD-0010 — Deterministic tool selection (temperature = 0)

- **Status:** Accepted (2026-12-10)
- **Relates to:** AD-0004 (forced schema), AD-0008 (false-answer gate)

## Context

The Reason node's job is to pick the next action. For a coverage assistant, the same question should
produce the same decision; sampling adds variance with no benefit to tool selection.

## Decision

Default the Reason adapter to **temperature = 0**. Tool selection is deterministic; the online eval
measures consistency (same verdict across reps) as a first-class metric.

## Why

- Reproducibility: a given question maps to a stable trajectory and verdict.
- Removes a variance source when reading the eval, so a regression is attributable to a change, not
  to sampling noise.
- A future escalation **advisory draft** (self-consistency with temperature > 0 over N samples) is a
  separate, labelled concern — it would sample only the human-facing explanation, never the verdict.

## Consequences

- (+) Stable, attributable behaviour; cleaner eval signal.
- (-) No sampling diversity where none is wanted (acceptable here).

## Alternatives considered

1. **temperature > 0 for the loop.** Rejected: variance in the safety-critical decision path.
2. **Self-consistency voting on the verdict.** Rejected: the verdict is deterministic by design
   (AD-0002); voting belongs to the advisory explanation only.
