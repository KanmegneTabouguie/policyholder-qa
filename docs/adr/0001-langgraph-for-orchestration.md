# AD-0001 — LangGraph for the ReAct loop

- **Status:** Accepted (2026-12-10)
- **Relates to:** AD-0002 (deterministic grounding), AD-0007 (guard + bounded loop)

## Context

The agent runs a bounded reason -> act -> observe loop. We need an orchestration mechanism that
keeps the loop explicit and traceable without owning the coverage rule (that stays in the domain).

## Decision

Use **LangGraph** as an infrastructure adapter (`infrastructure/graph.py`): a `StateGraph` with a
Reason node (`LlmPort`) and a CallTool node (`PolicyPort` + `get_coverage`), reusing the same guard
and bounds as the plain loop (`application/answer.py`). The plain loop is kept as the reference
implementation; `tests/test_graph.py` asserts the graph yields the **same `Answer`** as the plain
loop for the same scripted decisions.

## Why

- Explicit nodes/edges make the loop, the grounding guard and the budget bound visible and
  controllable, unlike a high-level `AgentExecutor` that hides the loop.
- Per-node events map cleanly to Langfuse traces (AI-Act traceability).
- The framework-free core stays runnable without LangGraph, so the offline eval and the equivalence
  test do not depend on it.

## Consequences

- (+) Traceable, testable orchestration; a clear seat for the guard and the budget cap.
- (+) The deterministic core remains runnable and verifiable without LangGraph.
- (-) An extra dependency and a little wiring versus a plain loop (kept as the reference).

## Alternatives considered

1. **Plain Python loop only.** Simple; loses the explicit graph and standard tracing hooks. Kept as
   the reference, with LangGraph as the runtime (per the framework-selection rubric: climb one layer
   only for a concrete need — here, traceable orchestration + a learning objective).
2. **LangChain `AgentExecutor` / high-level agents.** Rejected: hides the loop and weakens control
   over the grounding guard and the budget bound.
