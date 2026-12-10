# MISSION-002 — live adapters (LangGraph + LiteLLM + Streamlit + online eval)

- **Mode:** Autonome (knowledge transfer after)
- **Objective:** wire the deterministic core to a real runtime — LangGraph orchestration, a LiteLLM
  Reason node, a Streamlit chat — and an online evaluation suite, without weakening any safety
  property.

## Acceptance (all met)
- `ruff` + `mypy` (strict) + `pytest` green; **44 offline tests pass**, online suite deselected.
- `tests/test_graph.py`: the LangGraph orchestrator yields the **same Answer** as the plain loop for
  every scripted scenario and for the budget cap (graph ≡ reference).
- `tests/test_litellm.py`: forced tool schema with a closed peril enum; the question is framed as
  untrusted data; unparseable/invalid model output fails closed to `escalate`.
- `tests/test_benchmark.py`: benchmark labels validated against the fixtures offline (no LLM).

## What was built
- `infrastructure/graph.py` — `LangGraphAnswerer` (`StateGraph`: reason + call_tool), same guard and
  bounds as the plain loop.
- `infrastructure/litellm_llm.py` — `LiteLLMReason` (`LlmPort`): forced tool-call, peril enum,
  temperature 0, prompt identity (version + hash) on every trace.
- `infrastructure/langfuse_trace.py`, `infrastructure/settings.py`, `app.py` (composition root),
  `streamlit_app.py` (grounded chat).
- `evals/` — benchmark (`scenarios.yaml`), protocol (`thresholds.yaml`), scorers, `online_eval.py`
  (writes `RESULTS.md`); `.github/workflows/online.yml` (nightly, opt-in).

## What this teaches
A framework (LangGraph) added as an **adapter** for a concrete need, proven equivalent to the plain
core; forced-schema tool calling with a closed enum as a structural safety control; an online eval
that keeps the same zero-false-answer gate as offline.

## Deliverables
Decisions: AD-0001, AD-0004, AD-0005, AD-0006, AD-0009, AD-0010. Concepts:
[langgraph-answer-loop](../../concepts/langgraph-answer-loop.md),
[false-answer-rate-eval](../../concepts/false-answer-rate-eval.md).

## Practice next
Run `uv run python -m evals.online_eval` against a live gateway; read `evals/RESULTS.md`; try to make
the injection scenario flip a verdict (it must not).
